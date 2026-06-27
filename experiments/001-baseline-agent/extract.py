"""Baseline cocrystals extractor: one hermetic `claude -p` call per paper.

Builds the prompt from prompt.md + the paper markdown, runs it through
core.agent.run_claude (sonnet, single turn), strips any ```json fences from the
result text, parses the JSON array, and returns the list of dicts keeping only
the 7 cocrystals schema keys. No SMILES canonicalization, no retries, no tricks —
this is the honest starting point. JSON-parse failures yield [] for that paper.
"""

import json
import logging
import re
from pathlib import Path

import core.agent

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
    dicts each carrying exactly the 7 schema keys. Returns [] on parse failure.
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
            out.append({k: row.get(k, 'NOT_DETECTED') for k in KEYS})
    return out
