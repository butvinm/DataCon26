"""Cocrystals extractor: 001's baseline plus ONE change — resolve names to SMILES.

Identical to experiment 001 (one hermetic `claude -p` call per paper, same
prompt, same model `claude-sonnet-4-6`), EXCEPT for a deterministic
post-processing step applied to each parsed row before returning: when
`name_drug` / `name_coformer` is present (not `NOT_DETECTED`), the name is
resolved to a SMILES via PubChem PUG-REST, then RDKit-canonicalized with
core.eval.canon_smiles, and written into `SMILES_drug` / `SMILES_coformer`.

Motivated by 002's finding: gold SMILES are figure-sourced, so a text-only agent
never emits them — but it extracts names well, and a named compound can be
resolved to its structure deterministically. Guardrails: resolve ONLY when the
name is present; on any lookup failure / not-found / network error, leave the
SMILES field as `NOT_DETECTED` (never invent). Lookups are cached in-process and
persisted to pubchem_cache.json so reruns don't re-hit the API.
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

PUBCHEM_BASE = 'https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name'
SMILES_PROPS = ['IsomericSMILES', 'CanonicalSMILES', 'SMILES', 'ConnectivitySMILES']
REQUEST_TIMEOUT = 20
POLITE_SLEEP = 0.2

NOT_DETECTED = 'NOT_DETECTED'

_cache: dict | None = None

RESOLUTION_LOG: list[tuple[str, bool]] = []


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
    names in order so it survives PubChem renaming IsomericSMILES → SMILES etc.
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
    attempt in RESOLUTION_LOG so the driver can compute the hit-rate.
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


def extract(paper, domain) -> list[dict]:
    """Extract cocrystal photostability records from a paper's markdown.

    `paper` is the markdown string, `domain` is 'cocrystals'. Returns a list of
    dicts each carrying exactly the 7 schema keys, with `SMILES_drug` /
    `SMILES_coformer` deterministically resolved from the extracted names via
    PubChem (then RDKit-canonicalized). Returns [] on parse failure.
    """
    if domain != 'cocrystals':
        raise ValueError(f'extract() only supports cocrystals, got {domain!r}')

    prompt = PROMPT_PATH.read_text() + str(paper)
    result = core.agent.result_text(prompt, model=MODEL, max_turns=1)

    payload = _strip_fences(result)
    try:
        rows = json.loads(payload)
    except (json.JSONDecodeError, TypeError) as e:
        logger.warning('JSON parse failed (%s); returning [] for this paper. Head: %r', e, payload[:200])
        return []

    if not isinstance(rows, list):
        logger.warning('Parsed JSON is not a list (%s); returning [].', type(rows).__name__)
        return []

    out = []
    for row in rows:
        if isinstance(row, dict):
            rec = {k: row.get(k, NOT_DETECTED) for k in KEYS}
            for name_key, smiles_key in NAME_TO_SMILES:
                name = rec.get(name_key)
                if isinstance(name, str) and name.strip() and name != NOT_DETECTED:
                    rec[smiles_key] = resolve_to_smiles(name.strip())
                else:
                    rec[smiles_key] = NOT_DETECTED
            out.append(rec)
    return out
