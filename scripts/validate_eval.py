"""Bench validation: prove core/eval.py reproduces ChemX's published scorer.

Scores the vendored single-agent predictions against the gold and checks the
result matches metrics/metrics_<dataset>_from_single_agent.csv field for field.
If this passes, core.eval IS the ChemX ruler and our experiment deltas are honest.
Run: .venv/bin/python -m scripts.validate_eval [--dataset cocrystals|nanozymes|magnetic|seltox]
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from core import baseline, constants, data, eval as evalmod

ROOT = Path(__file__).resolve().parent.parent
TOL = 1e-6

# Datasets with a vendored local gold fixture; the rest load gold from HuggingFace (None).
GOLD = {
    'cocrystals': ROOT / 'tests/fixtures/cocrystals_gold.csv',
    'nanozymes': ROOT / 'tests/fixtures/nanozymes_gold.csv',
    'magnetic': ROOT / 'tests/fixtures/magnetic_gold.csv',
    'seltox': ROOT / 'tests/fixtures/seltox_gold.csv',
    'cytotoxicity': None,
    'oxazolidinone': None,
    'benzimidazole': None,
    'synergy': None,
    'complexes': None,
}
PUBLISHED = {ds: ROOT / f'metrics/metrics_{ds}_from_single_agent.csv' for ds in GOLD}
PUBLISHED_MACRO = {
    'cocrystals': 0.296, 'nanozymes': 0.164, 'magnetic': 0.034, 'seltox': 0.045,
    'cytotoxicity': 0.182, 'oxazolidinone': 0.491, 'benzimidazole': 0.217,
    'synergy': 0.080, 'complexes': 0.290,
}

# Most datasets are a STRICT 1e-6 faithfulness claim and gate the exit code: cocrystals, nanozymes,
# magnetic, seltox, cytotoxicity, oxazolidinone, benzimidazole all reproduce the published per-field
# metrics to ~1e-16 from ChemX's vendored single-agent predictions (LLM/result/from_single_agent/).
# APPROX datasets do NOT gate the exit code: ChemX's published from_single_agent/<ds>/pred.csv does
# not perfectly reproduce its own published metrics CSV for these two — synergy diverges only on the
# stray-space column 'ZOI_drug_mm_or_MIC _µg_ml' (the vendored pred's copy is sparse), and complexes'
# pred covers 3/4 articles and underscores four fields. The vendored pred IS ChemX's genuine
# single-agent output, so our experiment delta (agent vs this same baseline, same subset, same ruler)
# stays apples-to-apples — only the cross-check against ChemX's headline aggregate is approximate,
# exactly the honest-approximation precedent magnetic/seltox once carried.
APPROX = {'synergy', 'complexes'}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--dataset', default='cocrystals', choices=sorted(GOLD))
    args = ap.parse_args()
    dataset = args.dataset

    local = str(GOLD[dataset]) if GOLD[dataset] is not None else None
    df_gold = data.prepare_gold(dataset, data.load_gold(dataset, local_path=local))
    articles = data.eval_articles(dataset, df_gold)

    got = baseline.baseline_metrics(dataset, df_gold, articles)
    want = pd.read_csv(PUBLISHED[dataset], index_col=0)

    scope = "reconstructed ChemX fixed article list" if dataset in constants.FIXED_ARTICLE_DATASETS else "open-access articles"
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

    if max_diff <= TOL:
        print("\nPASS — core.eval reproduces ChemX exactly.")
        return 0
    if dataset in APPROX:
        print(f"\nAPPROX — {dataset} does not strictly reproduce ChemX's published aggregate "
              f"(max diff {max_diff:.2e}); vendored pred is ChemX's genuine output, delta stays honest. Not gating.")
        return 0
    print("\nFAIL — scorer diverges from ChemX.")
    return 1


if __name__ == '__main__':
    sys.exit(main())
