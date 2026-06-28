"""Multimodal cocrystals extractor: 003's name->SMILES recipe + VISION.

Identical post-step to experiment 003 (RDKit-canonicalize agent SMILES, then
PubChem name->SMILES as a fallback for any SMILES still NOT_DETECTED), but the
agent call is multimodal: the PDF pages are rendered to PNGs and the agent is
granted a `Read` tool over that image dir (`run_claude(allowed_tools=['Read'],
add_dirs=[image_dir])`). The prompt lists the page-image paths and instructs the
agent to Read every one and translate the drug/coformer 2D structure diagrams
directly into SMILES (the cocrystals gold SMILES are figure-sourced).

`paper` here is the custom dict {'markdown': str, 'image_dir': str} produced by
run.py's loader (NOT a bare markdown string). Vision is additive: figure-read
SMILES are taken first; PubChem fallback fills only the names the agent could not
read a structure for. Guardrails from 003 preserved: resolve ONLY when the name
is present; on any failure leave the SMILES NOT_DETECTED (never invent).
"""

import json
import logging
import re
import time
import urllib.parse
from pathlib import Path

import requests

import core.agent
import core.eval

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).resolve().parent / 'prompt.md'
CACHE_PATH = Path(__file__).resolve().parent / 'pubchem_cache.json'

KEYS = [
    'name_cocrystal',
    'ratio_cocrystal',
    'name_drug',
    'SMILES_drug',
    'name_coformer',
    'SMILES_coformer',
    'photostability_change',
]

NAME_TO_SMILES = [
    ('name_drug', 'SMILES_drug'),
    ('name_coformer', 'SMILES_coformer'),
]

MODEL = 'claude-sonnet-4-6'
MAX_TURNS = 40
TIMEOUT = 900

PUBCHEM_BASE = 'https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name'
SMILES_PROPS = ['IsomericSMILES', 'CanonicalSMILES', 'SMILES', 'ConnectivitySMILES']
REQUEST_TIMEOUT = 20
POLITE_SLEEP = 0.2

NOT_DETECTED = 'NOT_DETECTED'

_cache: dict | None = None

RESOLUTION_LOG: list[tuple[str, bool]] = []
# Records, per (name, smiles_key), whether the agent itself produced a usable
# (RDKit-canonicalizable) SMILES from the figures BEFORE any PubChem fallback.
VISION_SMILES_LOG: list[tuple[str, bool]] = []


def _load_cache() -> dict:
    global _cache
    if _cache is None:
        if CACHE_PATH.exists():
            try:
                _cache = json.loads(CACHE_PATH.read_text())
            except (json.JSONDecodeError, OSError) as e:
                logger.warning('pubchem_cache.json unreadable (%s); starting empty.', e)
                _cache = {}
        else:
            _cache = {}
    return _cache


def _save_cache() -> None:
    if _cache is not None:
        CACHE_PATH.write_text(json.dumps(_cache, indent=2, sort_keys=True))


def _pubchem_lookup(name: str) -> str | None:
    """Hit PubChem PUG-REST for the SMILES of `name`. Returns the raw SMILES
    string, or None on any not-found / network / API failure. Tries property
    names in order so it survives PubChem renaming IsomericSMILES -> SMILES etc.
    """
    enc = urllib.parse.quote(name, safe='')
    for prop in SMILES_PROPS:
        url = f'{PUBCHEM_BASE}/{enc}/property/{prop}/TXT'
        try:
            r = requests.get(url, timeout=REQUEST_TIMEOUT)
        except requests.RequestException as e:
            logger.warning('PubChem network error for %r (%s): %s', name, prop, e)
            return None
        if r.status_code == 200:
            smiles = r.text.strip().splitlines()[0].strip() if r.text.strip() else ''
            return smiles or None
        if r.status_code == 404:
            return None
        if r.status_code == 400:
            continue
        logger.warning('PubChem HTTP %s for %r (%s)', r.status_code, name, prop)
        return None
    return None


def resolve_to_smiles(name: str) -> str:
    """Resolve a compound name to a canonical SMILES, or NOT_DETECTED on any
    failure. Cached in-process and persisted to pubchem_cache.json. Records the
    attempt in RESOLUTION_LOG so the driver can compute the fallback hit-rate.
    """
    cache = _load_cache()
    if name in cache:
        cached = cache[name]
        RESOLUTION_LOG.append((name, cached is not None))
        return cached if cached is not None else NOT_DETECTED

    time.sleep(POLITE_SLEEP)
    raw = _pubchem_lookup(name)
    canon = core.eval.canon_smiles(raw) if raw else None

    cache[name] = canon
    _save_cache()
    RESOLUTION_LOG.append((name, canon is not None))
    return canon if canon is not None else NOT_DETECTED


def _strip_fences(text: str) -> str:
    """Remove a leading/trailing ```json ... ``` fence if the model added one."""
    t = text.strip()
    m = re.match(r'^```(?:json)?\s*(.*?)\s*```$', t, flags=re.DOTALL)
    if m:
        return m.group(1).strip()
    return t


def _balanced_array(text: str) -> str | None:
    """Return the first top-level balanced JSON array substring in `text`, or None.

    Scans from the first '[' and tracks bracket depth, ignoring brackets inside
    JSON string literals (honoring backslash escapes). The multimodal agent
    (max_turns>1) sometimes narrates before/after the array despite the prompt,
    so we recover the array rather than dropping the whole paper.
    """
    start = text.find('[')
    if start == -1:
        return None
    depth = 0
    in_str = False
    esc = False
    for i in range(start, len(text)):
        c = text[i]
        if in_str:
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c == '[':
            depth += 1
        elif c == ']':
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
    return None


def _parse_rows(result: str) -> list | None:
    """Parse the agent's reply into a JSON list, tolerating fences and prose.

    Tries: (1) the whole stripped reply, (2) a ```json-fenced array, (3) the first
    balanced top-level array. Returns the list, or None if nothing parses to a list.
    """
    candidates = [_strip_fences(result)]
    fence = re.search(r'```(?:json)?\s*(\[.*?\])\s*```', result, flags=re.DOTALL)
    if fence:
        candidates.append(fence.group(1))
    arr = _balanced_array(result)
    if arr:
        candidates.append(arr)

    for cand in candidates:
        try:
            parsed = json.loads(cand)
        except (json.JSONDecodeError, TypeError):
            continue
        if isinstance(parsed, list):
            return parsed
    return None


def _list_images(image_dir: str) -> list[str]:
    d = Path(image_dir)
    return [str(p) for p in sorted(d.glob('page_*.png'))]


def extract(paper, domain) -> list[dict]:
    """Extract cocrystal photostability records from a paper, multimodally.

    `paper` is the dict {'markdown': str, 'image_dir': str} from run.py's loader.
    Builds the prompt = prompt.md (with the page-image paths spliced in) + the
    markdown, runs one hermetic multimodal `claude -p` (Read over image_dir), then
    applies 003's SMILES post-step: RDKit-canonicalize the agent's figure-read
    SMILES; for any SMILES still NOT_DETECTED, fall back to PubChem name->SMILES.
    Returns [] on parse failure.
    """
    if domain != 'cocrystals':
        raise ValueError(f'extract() only supports cocrystals, got {domain!r}')

    if isinstance(paper, dict):
        markdown = paper.get('markdown', '')
        image_dir = paper.get('image_dir', '')
    else:
        markdown = str(paper)
        image_dir = ''

    images = _list_images(image_dir) if image_dir else []
    image_listing = '\n'.join(images) if images else '(no page images available)'

    prompt = PROMPT_PATH.read_text().replace('{IMAGE_PATHS}', image_listing) + str(markdown)

    add_dirs = [image_dir] if image_dir else None
    result = core.agent.run_claude(
        prompt,
        model=MODEL,
        allowed_tools=['Read'],
        add_dirs=add_dirs,
        max_turns=MAX_TURNS,
        timeout=TIMEOUT,
    ).get('result', '')

    rows = _parse_rows(result)
    if rows is None:
        logger.warning('JSON parse failed; returning [] for this paper. Head: %r', result.strip()[:200])
        return []

    out = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        rec = {k: row.get(k, NOT_DETECTED) for k in KEYS}
        for name_key, smiles_key in NAME_TO_SMILES:
            name = rec.get(name_key)
            raw_smiles = rec.get(smiles_key)

            # 1) Prefer the agent's figure-read SMILES, canonicalized.
            vision_canon = None
            if isinstance(raw_smiles, str) and raw_smiles.strip() and raw_smiles != NOT_DETECTED:
                vision_canon = core.eval.canon_smiles(raw_smiles.strip())
            VISION_SMILES_LOG.append((str(name), vision_canon is not None))

            if vision_canon is not None:
                rec[smiles_key] = vision_canon
                continue

            # 2) Fallback: resolve the name via PubChem (003's mechanism).
            if isinstance(name, str) and name.strip() and name != NOT_DETECTED:
                rec[smiles_key] = resolve_to_smiles(name.strip())
            else:
                rec[smiles_key] = NOT_DETECTED
        out.append(rec)
    return out
