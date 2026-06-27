"""Driver for experiment 002 — smiles-canon (cocrystals).

Runs the SMILES-canonicalizing extractor over the 9 frozen cocrystals papers via
core.harness, writes results.csv, and prints our Macro-F1 vs the recomputed
single-agent baseline (0.345) plus per-paper predicted row counts.
"""

from pathlib import Path

import core.baseline
import core.data
import core.eval
import core.harness
import core.papers

from extract import extract

RESULTS_CSV = str(Path(__file__).resolve().parent / 'results.csv')


def main() -> None:
    df_gold = core.data.prepare_gold(
        'cocrystals',
        core.data.load_gold('cocrystals', local_path='tests/fixtures/cocrystals_gold.csv'),
    )
    subset = core.data.eval_subset('cocrystals', df_gold)
    loader = core.papers.make_loader(df_gold)

    metrics, preds = core.harness.run(extract, 'cocrystals', df_gold, loader, articles=subset)

    core.harness.write_results(metrics, RESULTS_CSV)

    ours = core.eval.macro_f1(metrics)
    base = core.eval.macro_f1(core.baseline.baseline_metrics('cocrystals', df_gold, subset))

    print('\n=== per-field metrics (ours) ===')
    print(metrics.to_string())

    print('\n=== per-paper predicted row counts ===')
    for article in subset:
        n = int((preds['pdf'] == article).sum()) if 'pdf' in preds else 0
        print(f'  {article}: {n}')

    print(f'\nMacro-F1 ours     = {ours:.3f}')
    print(f'Macro-F1 baseline = {base:.3f}')
    print(f'delta             = {ours - base:+.3f}')


if __name__ == '__main__':
    main()
