"""Production cocrystal-extraction module — the winning experiment 003 recipe.

Promoted from experiments/003-name-to-smiles (cocrystals Macro-F1 0.478 vs the
0.345 single-agent baseline). The recipe is: one hermetic ``claude -p`` call per
paper with a firm JSON-output prompt, then a deterministic post-step that resolves
each extracted compound name to a SMILES via PubChem PUG-REST and RDKit-canonicalizes
it (gold SMILES are figure-sourced, so a text-only agent never emits them, but a
named compound resolves to its structure deterministically).

Guardrails preserved from 003: resolve ONLY when the name is present (not
``NOT_DETECTED``); on any lookup failure / not-found / network error, leave the
SMILES field as ``NOT_DETECTED`` (never invent). Lookups are cached in-process and
persisted to ``pubchem_cache.json`` so reruns don't re-hit the API.

Adding a domain later is a prompt + schema entry: drop a prompt under
``solution/prompts/<domain>.md``, add the domain's scored columns to
``core.constants.EXTRACTED_COLUMNS``, and register a ``DomainConfig`` in ``DOMAINS``.
"""

import json
import logging
import os
import re
import threading
import time
import urllib.parse
from dataclasses import dataclass
from pathlib import Path

import requests

import core.agent
import core.eval
from core.constants import EXTRACTED_COLUMNS

logger = logging.getLogger(__name__)

PROMPTS_DIR = Path(__file__).resolve().parent / 'prompts'
CACHE_PATH = Path(__file__).resolve().parent / 'pubchem_cache.json'

MODEL = 'claude-sonnet-4-6'
NOT_DETECTED = 'NOT_DETECTED'

PUBCHEM_BASE = 'https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name'
SMILES_PROPS = ['IsomericSMILES', 'CanonicalSMILES', 'SMILES', 'ConnectivitySMILES']
REQUEST_TIMEOUT = 20
POLITE_SLEEP = 0.2


@dataclass(frozen=True)
class DomainConfig:
    """How to extract one domain: which prompt to use and which
    ``(name_col, smiles_col)`` pairs to resolve to SMILES after extraction. The
    scored schema columns come from ``core.constants.EXTRACTED_COLUMNS[domain]``.
    """

    prompt_path: Path
    resolve_pairs: tuple[tuple[str, str], ...]


DOMAINS: dict[str, DomainConfig] = {
    'cocrystals': DomainConfig(
        prompt_path=PROMPTS_DIR / 'cocrystals.md',
        resolve_pairs=(
            ('name_drug', 'SMILES_drug'),
            ('name_coformer', 'SMILES_coformer'),
        ),
    ),
}

_cache: dict | None = None

# Guards _cache, its persisted file, and RESOLUTION_LOG: resolve_to_smiles runs
# from harness worker threads (HARNESS_CONCURRENCY), so cache reads/writes and the
# log append must not interleave.
_cache_lock = threading.Lock()

RESOLUTION_LOG: list[tuple[str, bool]] = []


def reset_resolution_log() -> None:
    """Clear the in-process resolution log so a fresh run's hit-rate isn't
    contaminated by a previous run's entries in the same process.
    """
    with _cache_lock:
        RESOLUTION_LOG.clear()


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
    """Persist the cache atomically: write a sibling temp file, then os.replace
    it over CACHE_PATH so a concurrent writer can never observe a partial file.
    """
    if _cache is None:
        return
    payload = json.dumps(_cache, indent=2, sort_keys=True)
    tmp = CACHE_PATH.with_suffix(f'.{os.getpid()}.{threading.get_ident()}.tmp')
    tmp.write_text(payload)
    os.replace(tmp, CACHE_PATH)


def _pubchem_lookup(name: str) -> str | None:
    """Hit PubChem PUG-REST for the SMILES of ``name``. Returns the raw SMILES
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
            if smiles:
                return smiles
            continue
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
    attempt in RESOLUTION_LOG so callers can compute the hit-rate.
    """
    with _cache_lock:
        cache = _load_cache()
        if name in cache:
            cached = cache[name]
            RESOLUTION_LOG.append((name, cached is not None))
            return cached if cached is not None else NOT_DETECTED

    time.sleep(POLITE_SLEEP)
    raw = _pubchem_lookup(name)
    canon = core.eval.canon_smiles(raw) if raw else None

    with _cache_lock:
        cache = _load_cache()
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


def extract(paper_markdown: str, domain: str) -> list[dict]:
    """Extract structured records from a paper's markdown for ``domain``.

    Runs one hermetic ``claude -p`` call with the domain's prompt, parses the JSON
    array from the result, keeps exactly the domain's scored columns, then resolves
    each configured name column to a canonical SMILES via PubChem. Returns a list of
    dicts each carrying exactly the schema keys. Returns ``[]`` on parse failure.

    Raises ``ValueError`` for an unsupported domain.
    """
    config = DOMAINS.get(domain)
    if config is None:
        raise ValueError(
            f'Unsupported domain {domain!r}. Supported: {sorted(DOMAINS)}'
        )

    columns = EXTRACTED_COLUMNS[domain]
    prompt = config.prompt_path.read_text() + str(paper_markdown)
    result = core.agent.run_claude(prompt, model=MODEL, max_turns=1).get('result', '')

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
        if not isinstance(row, dict):
            continue
        rec = {k: row.get(k, NOT_DETECTED) for k in columns}
        for name_key, smiles_key in config.resolve_pairs:
            name = rec.get(name_key)
            if isinstance(name, str) and name.strip() and name != NOT_DETECTED:
                rec[smiles_key] = resolve_to_smiles(name.strip())
            else:
                rec[smiles_key] = NOT_DETECTED
        out.append(rec)
    return out
