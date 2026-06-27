"""Cocrystals extractor: 001's baseline plus ONE change — canonicalize SMILES.

Identical to experiment 001 (one hermetic `claude -p` call per paper, same
prompt, same model), EXCEPT: after parsing the model's JSON rows, the predicted
`SMILES_drug` and `SMILES_coformer` are RDKit-canonicalized via
core.eval.canon_smiles before returning. core.eval canonicalizes gold SMILES but
matches predictions raw, so canonicalizing the predictions lets them match.
JSON-parse failures still yield [] for that paper.
"""

import json
import logging
import re
from pathlib import Path

import core.agent
import core.eval

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).resolve().parent / 'prompt.md'

KEYS = [
    'name_cocrystal',
    'ratio_cocrystal',
    'name_drug',
    'SMILES_drug',
    'name_coformer',
    'SMILES_coformer',
    'photostability_change',
]

SMILES_KEYS = ['SMILES_drug', 'SMILES_coformer']

MODEL = 'claude-sonnet-4-6'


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
    dicts each carrying exactly the 7 schema keys, with the two SMILES fields
    RDKit-canonicalized. Returns [] on parse failure.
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
            rec = {k: row.get(k, 'NOT_DETECTED') for k in KEYS}
            for k in SMILES_KEYS:
                rec[k] = core.eval.canon_smiles(rec[k])
            out.append(rec)
    return out
