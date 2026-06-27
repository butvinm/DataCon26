"""Nanozymes extractor: one hermetic `claude -p` call per paper.

Builds the prompt from prompt.md + the paper markdown, runs it through
core.agent.run_claude (sonnet, single turn), strips any ```json fences, parses
the JSON array, and returns the list of dicts keeping only the 20 nanozymes
schema keys. No name->SMILES (nanozymes are identified by formula, not SMILES).

A deterministic FORMAT-normalization step mirrors how core.eval normalizes the
gold so predictions are scored on an even footing (the scorer does exact-string
multiset matching and does NOT normalize predictions):

  - The eleven numeric columns are float64 in the gold, so a present value is
    rendered like Python's ``str(float(x))`` (``25`` -> ``25.0``, ``0.005`` ->
    ``0.005``), mirroring pandas' ``astype(str)``. A comma decimal is converted
    to a period first, exactly as core's ``convert_comma`` does to the gold.
  - For the eight pure-float columns a missing value is rendered ``nan`` (the
    string the gold's NaN becomes), since that is the gold's encoding of a
    missing numeric. The three size columns (length/width/depth) are object
    dtype in the gold, so their present values are kept as written (ranges like
    ``20-30`` survive) and missing is ``nan``.
  - Categorical columns keep ``NOT_DETECTED`` (the gold's missing token there).

JSON-parse failures yield [] for that paper.
"""

import json
import logging
import re
from pathlib import Path

import core.agent

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).resolve().parent / 'prompt.md'

KEYS = [
    'formula', 'activity', 'syngony', 'length', 'width', 'depth', 'surface',
    'km_value', 'km_unit', 'vmax_value', 'vmax_unit', 'reaction_type',
    'c_min', 'c_max', 'c_const', 'c_const_unit', 'ccat_value', 'ccat_unit',
    'ph', 'temperature',
]

FLOAT_COLS = {
    'km_value', 'vmax_value', 'c_min', 'c_max', 'c_const', 'ccat_value',
    'ph', 'temperature',
}
DIM_COLS = {'length', 'width', 'depth'}

MODEL = 'claude-sonnet-4-6'
NOT_DETECTED = 'NOT_DETECTED'
MISSING_TOKENS = {'', 'none', 'null', 'na', 'n/a', 'nan', 'not_detected', 'not detected'}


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


def _norm_field(col: str, value) -> str:
    """Render one predicted cell to match the gold's normalized formatting."""
    if col in FLOAT_COLS:
        if _is_missing(value):
            return 'nan'
        try:
            return str(float(str(value).strip().replace(',', '.')))
        except (ValueError, TypeError):
            return 'nan'
    if col in DIM_COLS:
        if _is_missing(value):
            return 'nan'
        return str(value).strip()
    if _is_missing(value):
        return NOT_DETECTED
    return str(value).strip()


def extract(paper, domain) -> list[dict]:
    """Extract nanozyme kinetic records from a paper's markdown.

    `paper` is the markdown string, `domain` is 'nanozymes'. Returns a list of
    dicts each carrying exactly the 20 schema keys, format-normalized to the
    gold's conventions. Returns [] on parse failure.
    """
    if domain != 'nanozymes':
        raise ValueError(f'extract() only supports nanozymes, got {domain!r}')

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
