"""ChemX dataset loading + the gold/prediction preparation that feeds eval.

`prepare_gold` and `prepare_pred` reproduce ChemX metric_calc.main() exactly:
open-access filter, normalization, lowercased `pdf` keys, and the per-dataset
`.pdf` suffix on predictions. `eval_subset` selects the small frozen set of
articles we iterate on (kept small because each article costs `claude -p` turns).
"""

import pandas as pd

from . import constants
from . import eval as evalmod


def load_gold(dataset: str, local_path: str | None = None) -> pd.DataFrame:
    """Load a ChemX gold dataset. Uses a local CSV when given (offline, exact),
    otherwise pulls the canonical HuggingFace `train` split.
    """
    if local_path is not None:
        return pd.read_csv(local_path)
    from datasets import load_dataset
    return load_dataset(constants.DATASETS_IDS[dataset])["train"].to_pandas()


def prepare_gold(dataset: str, df: pd.DataFrame) -> pd.DataFrame:
    """Normalize, keep open-access rows only, lowercase `pdf`. Mirrors ChemX
    prepare_dataset + the lowercasing done in metric_calc.main().
    """
    df = evalmod.normalize_gold(dataset, df)
    df = df.loc[df['access'] == 1].copy()
    df['pdf'] = df['pdf'].apply(lambda x: str(x).lower())
    return df


def prepare_pred(dataset: str, df: pd.DataFrame) -> pd.DataFrame:
    """Apply ChemX's single_agent prediction handling: optional `.pdf` suffix,
    drop duplicates, lowercase `pdf`. No SMILES/number normalization (by design).
    """
    df = df.copy()
    if dataset in constants.PDF_SUFFIX_DATASETS:
        df['pdf'] = df['pdf'].apply(lambda x: f"{x}.pdf")
    df = evalmod.normalize_pred(dataset, df)
    df['pdf'] = df['pdf'].apply(lambda x: str(x).lower())
    return df


def eval_articles(dataset: str, df_gold_prepared: pd.DataFrame) -> list[str]:
    """The full set of articles ChemX scores over: unique open-access gold pdfs.

    For magnetic/seltox ChemX overrides this with set(np.load('src/<ds>_articles.npy')),
    a fixed list that is not committed to the ChemX repo and not in the HF datasets. We
    return constants.FIXED_ARTICLES, our exact reconstruction of those npy lists (verbatim
    ChemX constants + the 2 missing entries each, recovered from ChemX's published
    LLM/result/from_pdf/<ds>_result.csv) — RAW, not lowercased, because ChemX matches the
    raw npy strings against its lowercased gold/pred frames, so the mixed-case entries
    deliberately match nothing. Scoring over these 60/67 lists reproduces the published
    magnetic/seltox per-field metrics EXACTLY (validate_eval, max diff ~2e-16).
    """
    if dataset in constants.FIXED_ARTICLE_DATASETS:
        return list(constants.FIXED_ARTICLES[dataset])
    return sorted(df_gold_prepared['pdf'].unique())


def eval_subset(dataset: str, df_gold_prepared: pd.DataFrame, n: int = 8) -> list[str]:
    """The frozen eval subset of articles. Prefers the committed list at
    core/subsets/<dataset>.json (the papers we actually sourced + parsed); falls
    back to a deterministic first-n slice when no frozen list exists.
    """
    import json
    from pathlib import Path
    frozen = Path(__file__).resolve().parent / 'subsets' / f'{dataset}.json'
    if frozen.exists():
        return [str(a).lower() for a in json.loads(frozen.read_text())]
    return eval_articles(dataset, df_gold_prepared)[:n]
