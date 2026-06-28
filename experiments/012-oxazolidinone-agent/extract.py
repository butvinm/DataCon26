"""oxazolidinone extractor: one hermetic `claude -p` call per paper.

Ports the 011 benzimidazole table-aware single-call recipe to the oxazolidinone
antibiotic domain (linezolid-like 2-oxazolidinone scaffolds tested for
ANTIBACTERIAL activity). The schema is IDENTICAL to benzimidazole: build the
prompt from prompt.md + the paper markdown, run it through core.agent.result_text
(sonnet, single turn), strip any ```json fences, parse the JSON array, and return
the list of dicts keeping only the 7 oxazolidinone schema keys (compound_id,
smiles, target_type, target_relation, target_value, target_units, bacteria). The
unit of a record is one (compound x bacterium x measurement) cell of the
antibacterial-activity tables.

Two levers on top of table-aware extraction:

1. SMILES canonicalization (the cocrystals 002/003 lever). `core.eval`
   RDKit-canonicalizes the GOLD `smiles` (oxazolidinone is in the canon set, see
   core.eval.normalize_gold) but scores predictions RAW, so a raw text SMILES
   rarely matches the canonical gold. We RDKit-canonicalize any `smiles` the agent
   emits via `core.eval.canon_smiles` (unchanged if unparseable), so a
   paper-printed SMILES lands on the gold's canonical form. compound_ids here are
   paper codes (`2`, `3a`) not IUPAC names, so PubChem name->SMILES resolution
   (003) is useless and is deliberately NOT used.

2. FORMAT normalization to the gold's encodings, DERIVED from the actual
   HuggingFace gold via `core.data.prepare_gold('oxazolidinone', ...)` (there is
   NO local fixture). The oxazolidinone gold normalization is:
     - `target_value` is the ONLY numeric column, but it is OBJECT (str) in the
       raw gold, so `core.eval.normalize_gold` runs `convert_comma` over it which
       only swaps commas for periods and keeps the text VERBATIM: `125` stays
       `125`, `1.17` stays `1.17`, `18.75` stays `18.75` (NO trailing-zero
       changes, NO float `.0`). We mirror that: strip + comma->period, verbatim.
     - `target_relation` gold maps `"'='"` -> `=`; the agent emits `=` directly.
       (Observed gold relations: `=`, `>`.)
     - the other five columns are text: `fillna('NOT_DETECTED')` turns missing
       into NOT_DETECTED and present values are kept verbatim.

   MICRO SIGN DIRECTION IS THE OPPOSITE OF BENZIMIDAZOLE. The oxazolidinone gold
   `target_units` is the single value `μg/mL` written with the GREEK SMALL LETTER
   MU (U+03BC) — verified by codepoint inspection of the HF gold — NOT the MICRO
   SIGN (U+00B5) that the benzimidazole gold used. So we standardize predictions
   the OTHER way: MICRO SIGN (U+00B5) -> GREEK SMALL LETTER MU (U+03BC) on string
   values, so a unit the model wrote with the micro sign still matches the gold's
   Greek mu.

JSON-parse failures yield [] for that paper.
"""

import json
import logging
import os
import re
from pathlib import Path

# Oxazolidinone activity tables can be large (one subset paper has ~190 gold rows);
# many objects x 7 fields overflow the default per-response output cap mid-array, so the model
# returns a truncated / unwrapped stream and the whole paper is lost to []. Raise the budget to
# sonnet's 64k ceiling so the full array fits in ONE message. setdefault-respecting: set BEFORE
# core.agent imports it (core.agent.run_claude does env.setdefault, so an explicit value wins).
os.environ.setdefault('CLAUDE_CODE_MAX_OUTPUT_TOKENS', '64000')

import core.agent
import core.eval
from core import constants

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).resolve().parent / 'prompt.md'

KEYS = list(constants.EXTRACTED_COLUMNS['oxazolidinone'])

# target_value is the only NUMERIC column, but OBJECT in the raw gold: convert_comma
# keeps it verbatim (comma->period only). All other columns are categorical text.
NUMERIC = set(constants.NUMERIC_COLUMNS['oxazolidinone'])  # {'target_value'}
SMILES_COLS = set(constants.SMILES_COLS['oxazolidinone'])  # {'smiles'}
TEXT_COLS = set(KEYS) - NUMERIC - SMILES_COLS

MODEL = 'claude-sonnet-4-6'
# A long single-turn generation should complete rather than be killed mid-array; raise the
# per-call wall-clock ceiling above the core default.
TIMEOUT = 1800
NOT_DETECTED = 'NOT_DETECTED'
MISSING_TOKENS = {'', 'none', 'null', 'na', 'n/a', 'nan', 'not_detected', 'not detected'}

MICRO_SIGN = 'µ'   # MICRO SIGN U+00B5
GREEK_MU = 'μ'     # GREEK SMALL LETTER MU U+03BC — the codepoint the oxazolidinone gold uses


def _strip_fences(text: str) -> str:
    """Remove a leading/trailing ```json ... ``` fence if the model added one."""
    t = text.strip()
    m = re.match(r'^```(?:json)?\s*(.*?)\s*```$', t, flags=re.DOTALL)
    if m:
        return m.group(1).strip()
    return t


def _parse_rows(payload: str) -> list[dict]:
    """Recover the row objects from the model's output, tolerantly.

    Big oxazolidinone papers push the model to emit a stream that is sometimes NOT
    a clean JSON array: it may drop the wrapping `[ ]` and return bare
    comma-separated objects, or it may be truncated mid-array so the final object
    is incomplete. A strict `json.loads` loses the whole paper to []. So: try
    strict-array first; on failure, stream-decode each top-level `{...}` object
    with raw_decode, keeping every COMPLETE object and stopping cleanly at the
    first incomplete (truncated) one. Returns the list of dict rows.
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
    """Value-preserving representation fix: MICRO SIGN -> GREEK SMALL LETTER MU,
    so a unit the model wrote with the micro sign matches the gold's Greek mu.
    """
    return value.replace(MICRO_SIGN, GREEK_MU)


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
    """Extract oxazolidinone antibacterial-activity records from a paper's markdown.

    `paper` is the markdown string, `domain` is 'oxazolidinone'. Returns a list of
    dicts each carrying exactly the 7 schema keys, with `smiles` RDKit-canonicalized
    and the rest format-normalized to the gold's conventions. Returns [] on parse
    failure.
    """
    if domain != 'oxazolidinone':
        raise ValueError(f'extract() only supports oxazolidinone, got {domain!r}')

    prompt = PROMPT_PATH.read_text() + str(paper)
    result = core.agent.result_text(prompt, model=MODEL, max_turns=1, timeout=TIMEOUT)

    payload = _strip_fences(result)
    rows = _parse_rows(payload)
    if not rows:
        logger.warning('No rows recovered; returning [] for this paper. Head: %r', payload[:200])
        return []

    return [{k: _norm_field(k, row.get(k)) for k in KEYS} for row in rows]
