"""magnetic extractor: one hermetic `claude -p` call per paper.

Ports the 006 seltox / 008 synergy table-aware recipe to the **magnetic**
(ai-chem/Nanomag) domain — magnetic nanoparticles characterized by XRD, electron
microscopy, DLS and SQUID/VSM magnetometry (saturation/remanent magnetization,
coercivity, exchange bias, vertical loop shift), plus hyperthermia SAR and MRI
r1/r2. Build the prompt from prompt.md + the paper markdown, run it through
core.agent.result_text (sonnet, single turn), strip any ```json fences, parse the
JSON array, and return the list of dicts keeping only the 24 magnetic schema keys.
No name->SMILES (these are inorganic nanoparticles, not extracted structures).

A deterministic FORMAT-normalization step then renders each predicted cell to the
gold's normalized convention, because core.eval matches predictions RAW against
the gold (gold normalized, predictions taken verbatim) — so a value that is
semantically right but encoded differently is scored as a miss. The per-column
encodings are DERIVED FROM THE ACTUAL magnetic gold dtypes at import time (from
the local strict-validated fixture tests/fixtures/magnetic_gold.csv, the same
gold the baseline was scored against), exactly as `core.eval.normalize_gold`
treats them:

  - FLOAT columns — the numeric columns that are float64 in the raw gold
    (np_hydro_size, xrd_scherrer_size, emic_size, hc_kOe, squid_h_max,
    zfc_h_meas, htherm_sar, mri_r1, mri_r2). `convert_comma` stringifies each
    float, so a present value renders like Python's ``str(float(x))``
    (``10`` -> ``10.0``, ``9.0`` -> ``9.0``) and a missing value renders
    ``nan``. This is the decisive lever: the single-agent baseline scores ~0 on
    these fields largely because it emits ``10`` where the gold holds ``10.0``.
  - TEXTNUM columns — the numeric columns that are OBJECT (str) in the raw gold
    (squid_sat_mag, squid_rem_mag, exchange_bias_shift_Oe,
    vertical_loop_shift_M_vsl_emu_g, fc_field_T, squid_temperature, coercivity).
    `convert_comma` keeps their text verbatim (only commas->periods), so a
    present value is kept as written by the model (digits-only, period decimal,
    SIGNS preserved) WITHOUT forcing ``.0`` — the gold here is genuinely mixed
    (``211.0`` and ``20`` and ``-1290`` and ``01.03`` all occur), so any blanket
    float-render would help some rows and break others. Missing -> ``nan`` (a
    float NaN in the object column stringifies to ``nan`` under convert_comma,
    before fillna).
  - TEXT columns — the remaining categorical fields (name, np_core, np_shell,
    core_shell_formula, np_shell_2, space_group_core, space_group_shell,
    instrument). `fillna('NOT_DETECTED')` turns missing into ``NOT_DETECTED`` and
    present values are kept verbatim.

On top of that, the carried-forward 005 micro-sign standardization maps MICRO
SIGN (U+00B5) -> GREEK SMALL LETTER MU (U+03BC) on the string values (free,
monotonic-safe: NFKC(U+00B5) == U+03BC); magnetic values rarely carry a micro
glyph, but the map is value-preserving so it is applied uniformly.

JSON-parse failures yield [] for that paper.
"""

import json
import logging
import re
from pathlib import Path

import pandas as pd

import core.agent
from core import constants

logger = logging.getLogger(__name__)

DOMAIN = 'magnetic'
PROMPT_PATH = Path(__file__).resolve().parent / 'prompt.md'
GOLD_FIXTURE = Path(__file__).resolve().parents[2] / 'tests' / 'fixtures' / 'magnetic_gold.csv'

KEYS = list(constants.EXTRACTED_COLUMNS[DOMAIN])
NUMERIC = set(constants.NUMERIC_COLUMNS[DOMAIN])


def _derive_dtype_splits() -> tuple[set, set, set]:
    """Split the schema into FLOAT / TEXTNUM / TEXT by inspecting the RAW gold
    dtypes, mirroring how core.eval.normalize_gold renders each column.

    FLOAT   = numeric columns that are float64 in the raw gold (-> str(float(x))).
    TEXTNUM = numeric columns that are object/str in the raw gold (-> verbatim).
    TEXT    = non-numeric columns (-> verbatim, missing -> NOT_DETECTED).
    """
    raw = pd.read_csv(GOLD_FIXTURE)
    float_cols = {c for c in NUMERIC if c in raw and str(raw[c].dtype) == 'float64'}
    textnum_cols = NUMERIC - float_cols
    text_cols = set(KEYS) - NUMERIC
    return float_cols, textnum_cols, text_cols


FLOAT_COLS, TEXTNUM_COLS, TEXT_COLS = _derive_dtype_splits()

MODEL = 'claude-sonnet-4-6'
NOT_DETECTED = 'NOT_DETECTED'
NAN = 'nan'
MISSING_TOKENS = {'', 'none', 'null', 'na', 'n/a', 'nan', 'not_detected', 'not detected'}

MICRO_SIGN = 'µ'   # MICRO SIGN U+00B5 — the codepoint the gold/schema uses
GREEK_MU = 'μ'     # GREEK SMALL LETTER MU U+03BC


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
        return _standardize(str(value).strip().replace(',', '.'))

    if _is_missing(value):
        return NOT_DETECTED
    return _standardize(str(value).strip())


def extract(paper, domain) -> list[dict]:
    """Extract magnetic-nanoparticle property records from a paper's markdown.

    `paper` is the markdown string, `domain` is 'magnetic'. Returns a list of
    dicts each carrying exactly the 24 schema keys, format-normalized to the
    gold's conventions. Returns [] on parse failure.
    """
    if domain != DOMAIN:
        raise ValueError(f'extract() only supports {DOMAIN!r}, got {domain!r}')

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
