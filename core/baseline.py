"""The baseline-to-beat, recomputed over whatever article subset we evaluate on.

Key principle: we rarely score over the exact article set ChemX published (we can
only source some PDFs, and magnetic/seltox use fixed subsets). So the honest
comparison is to recompute the single-agent baseline over the SAME articles our
agent ran on, using ChemX's published predictions (vendored in core/baselines/).
Then "beat the baseline by X" is apples-to-apples regardless of subset.
"""

from pathlib import Path

import pandas as pd

from . import data
from . import eval as evalmod

BASELINES = Path(__file__).resolve().parent / 'baselines'


def baseline_metrics(dataset: str, df_gold: pd.DataFrame, articles: list[str]) -> pd.DataFrame:
    """Score ChemX's vendored single-agent predictions over `articles`. Returns the
    per-field metrics table; Macro-F1 is evalmod.macro_f1(...). df_gold must be
    prepared (data.prepare_gold) and `articles` lowercased to match.
    """
    path = BASELINES / f'{dataset}_single_agent.csv'
    if not path.exists():
        raise FileNotFoundError(f'No vendored baseline for {dataset}: {path}')
    df_pred = data.prepare_pred(dataset, pd.read_csv(path))
    return evalmod.score(dataset, df_gold, df_pred, articles)
