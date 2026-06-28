"""benzimidazole extractor: one hermetic `claude -p` call per paper.

Ports the 008 table-aware single-call recipe to the benzimidazole small-molecule
domain (benzimidazole/azole derivatives tested for ANTIBACTERIAL activity): build
the prompt from prompt.md + the paper markdown, run it through
core.agent.result_text (sonnet, single turn), strip any ```json fences, parse the
JSON array, and return the list of dicts keeping only the 7 benzimidazole schema
keys (compound_id, smiles, target_type, target_relation, target_value,
target_units, bacteria). The unit of a record is one (compound x bacterium x
measurement) cell of the antibacterial-activity tables.

Two levers on top of table-aware extraction:

1. SMILES canonicalization (the cocrystals 002/003 lever). `core.eval`
   RDKit-canonicalizes the GOLD `smiles` but scores predictions RAW, so a raw
   text SMILES rarely matches the canonical gold. We RDKit-canonicalize any
   `smiles` the agent emits via `core.eval.canon_smiles` (unchanged if
   unparseable), so a paper-printed SMILES lands on the gold's canonical form.
   compound_ids here are paper codes (`6a`, `35b`) not IUPAC names, so PubChem
   name->SMILES resolution (003) is useless and is deliberately NOT used; the
   agent emits the paper's textual SMILES or NOT_DETECTED.

2. FORMAT normalization to the gold's encodings, DERIVED from the actual
   HuggingFace gold via `core.data.prepare_gold('benzimidazole', ...)` (there is
   NO local fixture). The benzimidazole gold normalization is:
     - `target_value` is the ONLY numeric column, but it is OBJECT (str) in the
       raw gold, so `core.eval.normalize_gold` runs `convert_comma` over it which
       only swaps commas for periods and keeps the text VERBATIM: `128` stays
       `128`, `0.03` stays `0.03`, `15.625` stays `15.625` (NO trailing-zero
       changes, NO float `.0`). We mirror that: strip + comma->period, verbatim.
     - `target_relation` gold maps `"'='"` -> `=`; the agent emits `=` directly.
     - the other five columns are text: `fillna('NOT_DETECTED')` turns missing
       into NOT_DETECTED and present values are kept verbatim.
   The gold `target_units` carries the MICRO SIGN (U+00B5), e.g. `µg mL-1`,
   `µg/mL` — NOT the Greek mu. So we standardize predictions the OPPOSITE way to
   008: GREEK SMALL LETTER MU (U+03BC) -> MICRO SIGN (U+00B5) on string values,
   so a unit the model wrote with Greek mu still matches the gold's micro sign.

JSON-parse failures yield [] for that paper.
"""

import json
import logging
import os
import re
from pathlib import Path

# Benzimidazole activity tables are large (d2ra06667j = 186 gold rows, antibiotics10081002 = 104):
# 186 objects x 7 fields overflow the default per-response output cap mid-array, so the model
# returns a truncated / unwrapped stream and the whole paper is lost to []. Raise the budget to
# sonnet's 64k ceiling so the full array fits in ONE message. setdefault-respecting: set BEFORE
# core.agent imports it (core.agent.run_claude does env.setdefault, so an explicit value wins).
os.environ.setdefault('CLAUDE_CODE_MAX_OUTPUT_TOKENS', '64000')

import core.agent
import core.eval
from core import constants

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).resolve().parent / 'prompt.md'

KEYS = list(constants.EXTRACTED_COLUMNS['benzimidazole'])

# target_value is the only NUMERIC column, but OBJECT in the raw gold: convert_comma
# keeps it verbatim (comma->period only). All other columns are categorical text.
NUMERIC = set(constants.NUMERIC_COLUMNS['benzimidazole'])  # {'target_value'}
SMILES_COLS = set(constants.SMILES_COLS['benzimidazole'])  # {'smiles'}
TEXT_COLS = set(KEYS) - NUMERIC - SMILES_COLS

MODEL = 'claude-sonnet-4-6'
# A few benzimidazole papers drive long single-turn generations (antibiotics10081002, 104 rows,
# overran the 900s core default and was lost to []). Raise the per-call wall-clock ceiling so a
# slow-but-valid generation completes instead of being killed mid-array.
TIMEOUT = 1800
NOT_DETECTED = 'NOT_DETECTED'
MISSING_TOKENS = {'', 'none', 'null', 'na', 'n/a', 'nan', 'not_detected', 'not detected'}

MICRO_SIGN = 'µ'   # MICRO SIGN U+00B5 — the codepoint the benzimidazole gold uses
GREEK_MU = 'μ'     # GREEK SMALL LETTER MU U+03BC


def _strip_fences(text: str) -> str:
    """Remove a leading/trailing ```json ... ``` fence if the model added one."""
    t = text.strip()
    m = re.match(r'^```(?:json)?\s*(.*?)\s*```$', t, flags=re.DOTALL)
    if m:
        return m.group(1).strip()
    return t


def _parse_rows(payload: str) -> list[dict]:
    """Recover the row objects from the model's output, tolerantly.

    The big benzimidazole papers (186 / 104 rows) push the model to emit a stream
    that is sometimes NOT a clean JSON array: it may drop the wrapping `[ ]` and
    return bare comma-separated objects, or it may be truncated mid-array so the
    final object is incomplete. A strict `json.loads` loses the whole paper to [].
    So: try strict-array first; on failure, stream-decode each top-level `{...}`
    object with raw_decode, keeping every COMPLETE object and stopping cleanly at
    the first incomplete (truncated) one. Returns the list of dict rows.
    """
    payload = payload.strip()
    try:
        data = json.loads(payload)
        if isinstance(data, list):
            return [r for r in data if isinstance(r, dict)]
        if isinstance(data, dict):
            return [data]
    except (json.JSONDecodeError, TypeError):
        pass

    dec = json.JSONDecoder()
    out: list[dict] = []
    i = payload.find('{')
    n = len(payload)
    while i != -1 and i < n:
        try:
            obj, end = dec.raw_decode(payload, i)
        except json.JSONDecodeError:
            break
        if isinstance(obj, dict):
            out.append(obj)
        i = payload.find('{', end)
    return out


def _is_missing(value) -> bool:
    if value is None:
        return True
    return str(value).strip().lower() in MISSING_TOKENS


def _standardize(value: str) -> str:
    """Value-preserving representation fix: GREEK SMALL LETTER MU -> MICRO SIGN,
    so a unit the model wrote with Greek mu matches the gold's micro sign.
    """
    return value.replace(GREEK_MU, MICRO_SIGN)


def _norm_field(col: str, value) -> str:
    """Render one predicted cell to match the gold's normalized formatting."""
    if col in SMILES_COLS:
        if _is_missing(value):
            return NOT_DETECTED
        return core.eval.canon_smiles(str(value).strip())

    if col in NUMERIC:
        if _is_missing(value):
            return NOT_DETECTED
        return str(value).strip().replace(',', '.')

    if _is_missing(value):
        return NOT_DETECTED
    return _standardize(str(value).strip())


def extract(paper, domain) -> list[dict]:
    """Extract benzimidazole antibacterial-activity records from a paper's markdown.

    `paper` is the markdown string, `domain` is 'benzimidazole'. Returns a list of
    dicts each carrying exactly the 7 schema keys, with `smiles` RDKit-canonicalized
    and the rest format-normalized to the gold's conventions. Returns [] on parse
    failure.
    """
    if domain != 'benzimidazole':
        raise ValueError(f'extract() only supports benzimidazole, got {domain!r}')

    prompt = PROMPT_PATH.read_text() + str(paper)
    result = core.agent.result_text(prompt, model=MODEL, max_turns=1, timeout=TIMEOUT)

    payload = _strip_fences(result)
    rows = _parse_rows(payload)
    if not rows:
        logger.warning('No rows recovered; returning [] for this paper. Head: %r', payload[:200])
        return []

    return [{k: _norm_field(k, row.get(k)) for k in KEYS} for row in rows]
