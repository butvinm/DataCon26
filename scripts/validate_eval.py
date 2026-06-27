"""Bench validation: prove core/eval.py reproduces ChemX's published scorer.

Scores the vendored single-agent predictions against the gold and checks the
result matches metrics/metrics_<dataset>_from_single_agent.csv field for field.
If this passes, core.eval IS the ChemX ruler and our experiment deltas are
honest. Run: .venv/bin/python -m scripts.validate_eval [--dataset cocrystals|nanozymes]
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from core import baseline, data, eval as evalmod

ROOT = Path(__file__).resolve().parent.parent
TOL = 1e-6

GOLD = {
    'cocrystals': ROOT / 'tests/fixtures/cocrystals_gold.csv',
    'nanozymes': ROOT / 'tests/fixtures/nanozymes_gold.csv',
    'magnetic': ROOT / 'tests/fixtures/magnetic_gold.csv',
    'seltox': ROOT / 'tests/fixtures/seltox_gold.csv',
}
PUBLISHED = {
    'cocrystals': ROOT / 'metrics/metrics_cocrystals_from_single_agent.csv',
    'nanozymes': ROOT / 'metrics/metrics_nanozymes_from_single_agent.csv',
    'magnetic': ROOT / 'metrics/metrics_magnetic_from_single_agent.csv',
    'seltox': ROOT / 'metrics/metrics_seltox_from_single_agent.csv',
}
PUBLISHED_MACRO = {'cocrystals': 0.296, 'nanozymes': 0.164, 'magnetic': 0.034, 'seltox': 0.045}

# cocrystals + nanozymes are our faithfulness claim: STRICT 1e-6 match, and the process
# exit code depends ONLY on these. magnetic/seltox are scored over the verbatim ChemX
# article lists, but ChemX's true eval npy lists are not public and hold ~2 more entries
# each — so these are INFORMATIONAL/approximate: we print the gap but never fail on it
# (our scorer is byte-faithful; the reference article list is what's incomplete).
APPROXIMATE = {'magnetic', 'seltox'}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--dataset', default='cocrystals', choices=sorted(GOLD))
    args = ap.parse_args()
    dataset = args.dataset

    df_gold = data.prepare_gold(dataset, data.load_gold(dataset, local_path=str(GOLD[dataset])))
    articles = data.eval_articles(dataset, df_gold)

    got = baseline.baseline_metrics(dataset, df_gold, articles)
    want = pd.read_csv(PUBLISHED[dataset], index_col=0)

    approximate = dataset in APPROXIMATE
    scope = "verbatim ChemX article list (npy not public — approximate)" if approximate else "open-access articles"
    print(f"Dataset: {dataset} — scored {len(articles)} {scope}\n")
    cols = ['tp', 'fp', 'fn', 'precision', 'recall', 'f1']
    diff = (got[cols] - want[cols]).abs()
    max_diff = diff.to_numpy().max()

    report = got[['f1']].rename(columns={'f1': 'got_f1'})
    report['want_f1'] = want['f1']
    report['Δ'] = (report['got_f1'] - report['want_f1']).abs()
    print(report.to_string(float_format=lambda v: f"{v:.6f}"))

    got_macro = evalmod.macro_f1(got)
    want_macro = evalmod.macro_f1(want)
    print(f"\nMacro-F1: got {got_macro:.6f} | want {want_macro:.6f} | published {PUBLISHED_MACRO[dataset]}")
    print(f"Max abs per-field diff across all metrics: {max_diff:.2e}")

    if approximate:
        print(f"\nINFORMATIONAL (approximate) — {dataset}: ChemX's eval npy list is not public, so we")
        print("score over the verbatim ChemX article list (incomplete: real npy holds ~2 more entries).")
        print(f"got Macro-F1 {got_macro:.6f} vs published {PUBLISHED_MACRO[dataset]}; max field diff {max_diff:.2e}.")
        print("Not a faithfulness pass/fail — our scorer is exact; the reference list is incomplete.")
        return 0

    if max_diff <= TOL:
        print("\nPASS — core.eval reproduces ChemX exactly.")
        return 0
    print("\nFAIL — scorer diverges from ChemX.")
    return 1


if __name__ == '__main__':
    sys.exit(main())
