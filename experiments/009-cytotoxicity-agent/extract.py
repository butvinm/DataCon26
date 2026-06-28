"""cytotoxicity extractor: one hermetic `claude -p` call per paper.

Ports the 006 seltox / 008 synergy recipe to the cytotoxicity domain (engineered
nanoparticle cytotoxicity vs human/animal cell lines, viability assays): build
the prompt from prompt.md + the paper markdown, run it through
core.agent.result_text (sonnet, single turn), strip any ```json fences, parse
the JSON array, and return the list of dicts keeping only the 21 cytotoxicity
schema keys. No name->SMILES (these are nanomaterials identified by formula).

A deterministic FORMAT-normalization step then renders each predicted cell to
the gold's normalized convention, because core.eval matches predictions RAW
against the gold (gold normalized, predictions taken verbatim) — so a value that
is semantically right but encoded differently is scored as a miss. The
cytotoxicity gold's per-column encodings, DERIVED from the actual HuggingFace
gold dtypes via `core.data.prepare_gold('cytotoxicity', ...)` over the raw
`core.data.load_gold('cytotoxicity')` (there is NO local fixture), are:

  - EIGHT columns are float64 in the RAW gold, so `core.eval.normalize_gold`
    runs `convert_comma` over them (they are in `constants.NUMERIC_COLUMNS`),
    which stringifies each float — a present value renders like Python's
    ``str(float(x))`` (``10`` -> ``10.0``, ``-27`` -> ``-27.0``, ``91.09037``
    kept) and a missing value renders ``nan`` (the string a float NaN becomes).
    Verified: str(float(x)) == str(np.float64(x)) for all 5391 distinct gold
    float values, so the python-float rendering matches the gold byte-for-byte.
    This is the decisive lever: the single-agent baseline scores ~0 on the
    numeric viability/size/zeta fields purely because it emits ``10`` where the
    gold holds ``10.0`` (or omits the field).
  - ``time_hr`` is INT64 in the raw gold (never null), so `convert_comma` keeps
    it as an integer string (``24`` not ``24.0``). A stray ``24.0`` is trimmed
    to ``24`` to match. It has no gold NaN, so a missing prediction -> the inert
    ``NOT_DETECTED`` token (matches nothing, which is correct).
  - The remaining TWELVE columns are categorical text (NOT in NUMERIC_COLUMNS),
    so `fillna('NOT_DETECTED')` turns missing into ``NOT_DETECTED`` and present
    values are kept verbatim. Cytotoxicity has NO binary int flag columns.

On top of that, the carried-forward 005 micro-sign standardization maps MICRO
SIGN (U+00B5) -> GREEK SMALL LETTER MU (U+03BC) on the string values (free,
monotonic-safe: NFKC(U+00B5) == U+03BC). The cytotoxicity gold keeps units in
the column names (not the values), so values rarely carry a micro glyph, but the
map is value-preserving so it is applied uniformly.

The schema keys are plain ASCII; they are loaded VERBATIM from
`constants.EXTRACTED_COLUMNS['cytotoxicity']` so they cannot be typo'd.

JSON-parse failures yield [] for that paper.
"""

import json
import logging
import re
from pathlib import Path

import core.agent
from core import constants

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).resolve().parent / 'prompt.md'

KEYS = list(constants.EXTRACTED_COLUMNS['cytotoxicity'])

NUMERIC = set(constants.NUMERIC_COLUMNS['cytotoxicity'])

# Numeric column that is INT64 (not float64) in the raw gold: kept as an integer
# string by convert_comma, so it must NOT gain a trailing ``.0``. No gold NaN.
INTNUM_COLS = {'time_hr'}

# Numeric columns that are float64 in the raw gold: rendered str(float(x))
# (``10`` -> ``10.0``). Missing -> ``nan``.
FLOAT_COLS = NUMERIC - INTNUM_COLS

# Everything else: categorical text. Missing -> ``NOT_DETECTED``.
TEXT_COLS = set(KEYS) - NUMERIC

MODEL = 'claude-sonnet-4-6'
NOT_DETECTED = 'NOT_DETECTED'
NAN = 'nan'
MISSING_TOKENS = {'', 'none', 'null', 'na', 'n/a', 'nan', 'not_detected', 'not detected'}

MICRO_SIGN = 'µ'   # MICRO SIGN U+00B5 — the codepoint the gold/schema uses
GREEK_MU = 'μ'     # GREEK SMALL LETTER MU U+03BC

_TRAILING_ZERO = re.compile(r'^([+-]?\d+)\.0+$')


def _strip_fences(text: str) -> str:
    """Remove a leading/trailing ```json ... ``` fence if the model added one."""
    t = text.strip()
    m = re.match(r'^```(?:json)?\s*(.*?)\s*```$', t, flags=re.DOTALL)
    if m:
        return m.group(1).strip()
    return t


def _is_missing(value) -> bool:
    if value is None:
        return True
    return str(value).strip().lower() in MISSING_TOKENS


def _standardize(value: str) -> str:
    """Value-preserving representation fix: MICRO SIGN -> GREEK SMALL LETTER MU."""
    return value.replace(MICRO_SIGN, GREEK_MU)


def _trim_trailing_zero(v: str) -> str:
    m = _TRAILING_ZERO.match(v)
    return m.group(1) if m else v


def _norm_field(col: str, value) -> str:
    """Render one predicted cell to match the gold's normalized formatting."""
    if col in FLOAT_COLS:
        if _is_missing(value):
            return NAN
        try:
            return str(float(str(value).strip().replace(',', '.')))
        except (ValueError, TypeError):
            return NAN

    if col in INTNUM_COLS:
        if _is_missing(value):
            return NOT_DETECTED
        v = str(value).strip().replace(',', '.')
        try:
            return str(int(float(v)))
        except (ValueError, TypeError):
            return _trim_trailing_zero(v)

    if _is_missing(value):
        return NOT_DETECTED
    return _standardize(str(value).strip())


def extract(paper, domain) -> list[dict]:
    """Extract nanomaterial cytotoxicity records from a paper's markdown.

    `paper` is the markdown string, `domain` is 'cytotoxicity'. Returns a list of
    dicts each carrying exactly the 21 schema keys, format-normalized to the
    gold's conventions. Returns [] on parse failure.
    """
    if domain != 'cytotoxicity':
        raise ValueError(f'extract() only supports cytotoxicity, got {domain!r}')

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
            out.append({k: _norm_field(k, row.get(k)) for k in KEYS})
    return out
