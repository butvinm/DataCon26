"""Driver for experiment 010 — magnetic-agent (magnetic / Nanomag).

Runs the magnetic extractor over the 10 frozen magnetic papers via core.harness N
times (default 1), writes results.csv from the first (representative) run, and
prints the per-field F1 table (ours vs baseline) plus the N-run Macro-F1
mean +/- spread vs the single-agent baseline recomputed over the same subset.

magnetic is a FIXED_ARTICLE_DATASET and uses a LOCAL gold fixture: the gold is
loaded from tests/fixtures/magnetic_gold.csv (NOT HuggingFace) to match the
strict-validated baseline. core.data.eval_subset then reads the frozen
core/subsets/magnetic.json (10 papers).

Usage:  PYTHONPATH=. python experiments/010-magnetic-agent/run.py [N_RUNS]
"""

import statistics
import sys
from pathlib import Path

import core.baseline
import core.data
import core.eval
import core.harness
import core.papers

from extract import extract

DOMAIN = 'magnetic'
GOLD_FIXTURE = str(Path(__file__).resolve().parents[2] / 'tests' / 'fixtures' / 'magnetic_gold.csv')
RESULTS_CSV = str(Path(__file__).resolve().parent / 'results.csv')


def main() -> None:
    n_runs = int(sys.argv[1]) if len(sys.argv) > 1 else 1

    df_gold = core.data.prepare_gold(DOMAIN, core.data.load_gold(DOMAIN, local_path=GOLD_FIXTURE))
    subset = core.data.eval_subset(DOMAIN, df_gold)
    loader = core.papers.make_loader(df_gold)

    base_metrics = core.baseline.baseline_metrics(DOMAIN, df_gold, subset)
    base = core.eval.macro_f1(base_metrics)

    macros = []
    first_metrics = None
    for i in range(n_runs):
        metrics, preds = core.harness.run(extract, DOMAIN, df_gold, loader, articles=subset)
        m = core.eval.macro_f1(metrics)
        macros.append(m)
        if first_metrics is None:
            first_metrics = metrics
            core.harness.write_results(metrics, RESULTS_CSV)
        print(f'run {i + 1}/{n_runs}: Macro-F1 = {m:.4f}  (delta {m - base:+.4f})')

    cmp = first_metrics[['f1']].rename(columns={'f1': 'ours_f1'})
    cmp['base_f1'] = base_metrics['f1']
    cmp['delta'] = cmp['ours_f1'] - cmp['base_f1']
    print('\n=== per-field F1 (representative run 1 vs baseline) ===')
    print(cmp.round(3).to_string())

    mean = statistics.mean(macros)
    std = statistics.pstdev(macros) if len(macros) > 1 else 0.0
    print(f'\nruns               = {[round(x, 4) for x in macros]}')
    print(f'Macro-F1 ours      = {mean:.4f} +/- {std:.4f} (min {min(macros):.4f}, max {max(macros):.4f})')
    print(f'Macro-F1 baseline  = {base:.4f}')
    print(f'delta (mean - base)= {mean - base:+.4f}')


if __name__ == '__main__':
    main()
