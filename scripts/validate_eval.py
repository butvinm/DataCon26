"""Bench validation: prove core/eval.py reproduces ChemX's published scorer.

Scores the vendored single-agent cocrystals predictions against the gold and
checks the result matches metrics/metrics_cocrystals_from_single_agent.csv field
for field. If this passes, core.eval IS the ChemX ruler and our experiment deltas
are honest. Run: .venv/bin/python -m scripts.validate_eval
"""

import sys
from pathlib import Path

import pandas as pd

from core import baseline, data, eval as evalmod

ROOT = Path(__file__).resolve().parent.parent
DATASET = 'cocrystals'
GOLD = ROOT / 'tests/fixtures/cocrystals_gold.csv'
PUBLISHED = ROOT / 'metrics/metrics_cocrystals_from_single_agent.csv'
TOL = 1e-6


def main() -> int:
    df_gold = data.prepare_gold(DATASET, data.load_gold(DATASET, local_path=str(GOLD)))
    articles = data.eval_articles(DATASET, df_gold)

    got = baseline.baseline_metrics(DATASET, df_gold, articles)
    want = pd.read_csv(PUBLISHED, index_col=0)

    print(f"Scored {len(articles)} open-access articles\n")
    cols = ['tp', 'fp', 'fn', 'precision', 'recall', 'f1']
    diff = (got[cols] - want[cols]).abs()
    max_diff = diff.to_numpy().max()

    report = got[['f1']].rename(columns={'f1': 'got_f1'})
    report['want_f1'] = want['f1']
    report['Δ'] = (report['got_f1'] - report['want_f1']).abs()
    print(report.to_string(float_format=lambda v: f"{v:.6f}"))

    got_macro = evalmod.macro_f1(got)
    want_macro = evalmod.macro_f1(want)
    print(f"\nMacro-F1: got {got_macro:.6f} | want {want_macro:.6f} | published README 0.296")
    print(f"Max abs per-field diff across all metrics: {max_diff:.2e}")

    if max_diff <= TOL:
        print("\nPASS — core.eval reproduces ChemX exactly.")
        return 0
    print("\nFAIL — scorer diverges from ChemX.")
    return 1


if __name__ == '__main__':
    sys.exit(main())
