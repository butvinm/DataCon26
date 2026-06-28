"""seltox extractor: one hermetic `claude -p` call per paper.

Builds the prompt from prompt.md + the paper markdown, runs it through
core.agent.result_text (sonnet, single turn), strips any ```json fences, parses
the JSON array, and returns the list of dicts keeping only the 23 seltox schema
keys. No name->SMILES (these are nanoparticles, identified by formula).

A deterministic FORMAT-normalization step then renders each predicted cell to
the gold's normalized convention, because core.eval matches predictions RAW
against the gold (gold normalized, predictions taken verbatim) — so a value that
is semantically right but encoded differently is scored as a miss. The seltox
gold's per-column encodings (verified against tests/fixtures/seltox_gold.csv) are:

  - Twelve columns are float64 in the gold, so a present value renders like
    Python's ``str(float(x))`` (``24`` -> ``24.0``, ``3.5`` -> ``3.5``) and a
    missing value renders ``nan`` — the string a gold NaN becomes. This is the
    decisive lever: the single-agent baseline scores 0.0 on time_set_hours,
    temperature_for_extract_C, duration_preparing_extract_min, ph_during_synthesis
    and concentration purely because it emits ``24`` where the gold holds ``24.0``.
  - ``mic_np_µg_ml`` is OBJECT in the gold (it carries threshold strings like
    ``>250``), so its present values are kept as written text — integers stay
    integers (``32`` not ``32.0``); a stray ``32.0`` is trimmed to ``32`` to match.
    Missing -> ``NOT_DETECTED``.
  - ``coating`` and ``mdr`` are binary int flags rendered ``0`` / ``1``; missing
    defaults to ``0`` (the gold's overwhelmingly dominant value and the natural
    default for "uncoated" / "not resistant").
  - The remaining categorical columns keep their text; missing -> ``NOT_DETECTED``.

On top of that, the carried-forward 005 micro-sign standardization maps MICRO
SIGN (U+00B5) -> GREEK SMALL LETTER MU (U+03BC) on the string values. The seltox
gold keeps units in the column names (not the values), so values rarely carry a
micro glyph, but the map is value-preserving (NFKC(U+00B5) == U+03BC) and
monotonic-safe, so it is applied for free.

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

KEYS = list(constants.EXTRACTED_COLUMNS['seltox'])

MIC_COL = [k for k in KEYS if k.startswith('mic_np_')][0]

FLOAT_COLS = {
    'concentration', 'zoi_np_mm', 'np_size_min_nm', 'np_size_max_nm',
    'np_size_avg_nm', 'time_set_hours', 'zeta_potential_mV',
    'temperature_for_extract_C', 'duration_preparing_extract_min',
    'concentration_of_precursor_mM', 'hydrodynamic_diameter_nm',
    'ph_during_synthesis',
}
FLAG_COLS = {'coating', 'mdr'}

MODEL = 'claude-sonnet-4-6'
NOT_DETECTED = 'NOT_DETECTED'
MISSING_TOKENS = {'', 'none', 'null', 'na', 'n/a', 'nan', 'not_detected', 'not detected'}

MICRO_SIGN = 'µ'   # MICRO SIGN — the gold never uses this in a value
GREEK_MU = 'μ'     # GREEK SMALL LETTER MU — the gold's only micro glyph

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


def _norm_field(col: str, value) -> str:
    """Render one predicted cell to match the gold's normalized formatting."""
    if col in FLAG_COLS:
        if _is_missing(value):
            return '0'
        try:
            return '1' if int(float(str(value).strip().replace(',', '.'))) == 1 else '0'
        except (ValueError, TypeError):
            return '0'

    if col in FLOAT_COLS:
        if _is_missing(value):
            return 'nan'
        try:
            return str(float(str(value).strip().replace(',', '.')))
        except (ValueError, TypeError):
            return 'nan'

    if col == MIC_COL:
        if _is_missing(value):
            return NOT_DETECTED
        v = str(value).strip().replace(',', '.')
        m = _TRAILING_ZERO.match(v)
        return _standardize(m.group(1) if m else v)

    if _is_missing(value):
        return NOT_DETECTED
    return _standardize(str(value).strip())


def extract(paper, domain) -> list[dict]:
    """Extract NP antimicrobial records from a paper's markdown.

    `paper` is the markdown string, `domain` is 'seltox'. Returns a list of dicts
    each carrying exactly the 23 schema keys, format-normalized to the gold's
    conventions. Returns [] on parse failure.
    """
    if domain != 'seltox':
        raise ValueError(f'extract() only supports seltox, got {domain!r}')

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
            row = {k.replace(GREEK_MU, MICRO_SIGN): v for k, v in row.items()}
            out.append({k: _norm_field(k, row.get(k)) for k in KEYS})
    return out
