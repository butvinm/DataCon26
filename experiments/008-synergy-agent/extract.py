"""synergy extractor: one hermetic `claude -p` call per paper.

Ports the 006 seltox recipe to the synergy domain (silver/metal nanoparticle +
antibiotic antibacterial SYNERGY): build the prompt from prompt.md + the paper
markdown, run it through core.agent.result_text (sonnet, single turn), strip any
```json fences, parse the JSON array, and return the list of dicts keeping only
the 29 synergy schema keys. No name->SMILES (these are nanoparticles + named
drugs, not extracted structures).

A deterministic FORMAT-normalization step then renders each predicted cell to
the gold's normalized convention, because core.eval matches predictions RAW
against the gold (gold normalized, predictions taken verbatim) — so a value that
is semantically right but encoded differently is scored as a miss. The synergy
gold's per-column encodings, DERIVED from the actual HuggingFace gold dtypes via
`core.data.prepare_gold('synergy', core.data.load_gold('synergy'))` (there is NO
local fixture for synergy), are:

  - 17 columns are float64 in the RAW gold, so `core.eval.normalize_gold` runs
    `convert_comma` over them (they are in `constants.NUMERIC_COLUMNS`) which
    stringifies each float — a present value renders like Python's
    ``str(float(x))`` (``62`` -> ``62.0``, ``0.25`` -> ``0.25``) and a missing
    value renders ``nan`` (the string a float NaN becomes). This is the decisive
    lever: the single-agent baseline scores ~0 on most numeric synergy fields
    purely because it emits ``62`` where the gold holds ``62.0`` (or omits the
    field entirely).
  - 2 columns — ``NP_size_min_nm`` and ``zeta_potential_mV`` — are also numeric
    (in NUMERIC_COLUMNS) but are OBJECT in the raw gold, so `convert_comma`
    keeps their string text verbatim: integers stay integers (``50`` not
    ``50.0``), signed decimals stay as written (``-13.7``, ``-10``). A stray
    ``50.0`` is trimmed to ``50`` to match. Missing -> ``nan`` (a float NaN in
    the object column stringifies to ``nan`` under convert_comma, before fillna).
  - The remaining 10 columns are categorical text (NOT in NUMERIC_COLUMNS), so
    `fillna('NOT_DETECTED')` turns missing into ``NOT_DETECTED`` and present
    values are kept verbatim. Note: unlike seltox, synergy has NO binary int
    flags — ``MDR`` is free text (``R`` / ``r`` / ``Methicilin resistant`` /
    ``NOT_DETECTED``) and ``effect`` is ``NOT_DETECTED`` for every gold row.

On top of that, the carried-forward 005 micro-sign standardization maps MICRO
SIGN (U+00B5) -> GREEK SMALL LETTER MU (U+03BC) on the string values (free,
monotonic-safe: NFKC(U+00B5) == U+03BC). The synergy gold keeps units in the
column names (not the values), so values rarely carry a micro glyph, but the map
is value-preserving so it is applied uniformly.

The schema keys carry MICRO SIGN (U+00B5) and one has a stray space
(``'ZOI_drug_mm_or_MIC _µg_ml'``); they are loaded VERBATIM from
`constants.EXTRACTED_COLUMNS['synergy']` so they cannot be typo'd. Prediction
rows are matched to canonical keys through a whitespace/micro-normalized lookup
so a model that drops the stray space or emits GREEK MU in a key still maps.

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

KEYS = list(constants.EXTRACTED_COLUMNS['synergy'])

NUMERIC = set(constants.NUMERIC_COLUMNS['synergy'])

# Numeric columns that are OBJECT (not float64) in the raw gold: kept verbatim by
# convert_comma, so integers must NOT gain a trailing ``.0``. Missing -> ``nan``.
TEXTNUM_COLS = {'NP_size_min_nm', 'zeta_potential_mV'}

# Numeric columns that are float64 in the raw gold: rendered str(float(x)) by
# convert_comma (``62`` -> ``62.0``). Missing -> ``nan``.
FLOAT_COLS = NUMERIC - TEXTNUM_COLS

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


def _norm_key(k: str) -> str:
    """Collapse all whitespace and unify the micro glyph so a prediction key maps
    to its canonical schema key even if the model dropped the stray space in
    ``'ZOI_drug_mm_or_MIC _µg_ml'`` or emitted GREEK MU instead of MICRO SIGN.
    """
    return re.sub(r'\s+', '', str(k)).replace(GREEK_MU, MICRO_SIGN)


_KEY_LOOKUP = {_norm_key(k): k for k in KEYS}


def _norm_field(col: str, value) -> str:
    """Render one predicted cell to match the gold's normalized formatting."""
    if col in FLOAT_COLS:
        if _is_missing(value):
            return NAN
        try:
            return str(float(str(value).strip().replace(',', '.')))
        except (ValueError, TypeError):
            return NAN

    if col in TEXTNUM_COLS:
        if _is_missing(value):
            return NAN
        v = str(value).strip().replace(',', '.')
        return _standardize(_trim_trailing_zero(v))

    if _is_missing(value):
        return NOT_DETECTED
    return _standardize(str(value).strip())


def extract(paper, domain) -> list[dict]:
    """Extract NP+antibiotic synergy records from a paper's markdown.

    `paper` is the markdown string, `domain` is 'synergy'. Returns a list of dicts
    each carrying exactly the 29 schema keys, format-normalized to the gold's
    conventions. Returns [] on parse failure.
    """
    if domain != 'synergy':
        raise ValueError(f'extract() only supports synergy, got {domain!r}')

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
            canon = {}
            for k, v in row.items():
                ck = _KEY_LOOKUP.get(_norm_key(k))
                if ck is not None:
                    canon[ck] = v
            out.append({k: _norm_field(k, canon.get(k)) for k in KEYS})
    return out
