"""Run an experiment's extract() over the frozen eval subset and score it.

The harness is the bridge between an experiment and the bench: it loads each
article's paper, calls the experiment's `extract(paper, domain) -> rows`, tags
rows with the gold article id, and scores the assembled predictions with
core.eval. Predictions are tagged directly against gold ids, so only
drop-duplicates normalization is applied (the suffix/lowercase reconciliation in
data.prepare_pred is for ingesting ChemX's stored CSVs, not for live runs).

NOTE: `paper_loader` is the open seam. The ChemX datasets give gold annotations
and pdf *names*, not the PDF files — sourcing and parsing the actual papers
(marker-pdf → markdown + image captions, cached in core/cache/) is the next
piece of work (experiment 001). Until then this runs against any loader you pass.
"""

import traceback
from typing import Callable

import pandas as pd

from . import constants
from . import data
from . import eval as evalmod

ExtractFn = Callable[[object, str], list[dict]]
PaperLoader = Callable[[str], object]


def run(
    extract_fn: ExtractFn,
    dataset: str,
    df_gold: pd.DataFrame,
    paper_loader: PaperLoader,
    articles: list[str] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Score `extract_fn` on `dataset`. Returns (metrics, predictions).

    df_gold must already be prepared (data.prepare_gold). `articles` defaults to
    the frozen eval subset. The returned metrics table is what gets written to an
    experiment's results.csv; Macro-F1 is evalmod.macro_f1(metrics).
    """
    if articles is None:
        articles = data.eval_subset(dataset, df_gold)

    cols = constants.EXTRACTED_COLUMNS[dataset]
    rows: list[dict] = []
    for article in articles:
        try:
            paper = paper_loader(article)
            for row in extract_fn(paper, dataset):
                tagged = {c: row.get(c) for c in cols}
                tagged['pdf'] = article
                rows.append(tagged)
        except Exception:
            print(f"[harness] extract failed for {article}:\n{traceback.format_exc()}")

    df_pred = pd.DataFrame(rows, columns=cols + ['pdf']) if rows else pd.DataFrame(columns=cols + ['pdf'])
    df_pred = evalmod.normalize_pred(dataset, df_pred)

    metrics = evalmod.score(dataset, df_gold, df_pred, articles)
    return metrics, df_pred


def write_results(metrics: pd.DataFrame, path: str) -> None:
    """Persist the per-field metrics table as an experiment's results.csv."""
    metrics.to_csv(path)
