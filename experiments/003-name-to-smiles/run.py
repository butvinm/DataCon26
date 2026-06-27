"""Driver for experiment 003 — name-to-smiles (cocrystals).

Runs the name->SMILES extractor over the 9 frozen cocrystals papers via
core.harness, THREE times (the agent is nondeterministic; the name->SMILES
resolution itself is deterministic given the names). Saves results.csv from run
1 (representative), and reports: SMILES_drug / SMILES_coformer per-field F1, the
PubChem resolution hit-rate, and the 3-run Macro-F1 mean +/- spread vs the
recomputed ChemX single-agent baseline (0.345).
"""

import statistics
from pathlib import Path

import core.baseline
import core.data
import core.eval
import core.harness
import core.papers

import extract as extract_mod
from extract import extract

RESULTS_CSV = str(Path(__file__).resolve().parent / 'results.csv')
N_RUNS = 3


def main() -> None:
    df_gold = core.data.prepare_gold(
        'cocrystals',
        core.data.load_gold('cocrystals', local_path='tests/fixtures/cocrystals_gold.csv'),
    )
    subset = core.data.eval_subset('cocrystals', df_gold)
    loader = core.papers.make_loader(df_gold)

    base = core.eval.macro_f1(core.baseline.baseline_metrics('cocrystals', df_gold, subset))

    macros = []
    smiles_drug_f1 = []
    smiles_coformer_f1 = []
    hit_rates = []

    for i in range(N_RUNS):
        extract_mod.RESOLUTION_LOG.clear()
        metrics, preds = core.harness.run(extract, 'cocrystals', df_gold, loader, articles=subset)

        if i == 0:
            core.harness.write_results(metrics, RESULTS_CSV)
            print('\n=== per-field metrics (run 1, representative) ===')
            print(metrics.to_string())

        macros.append(core.eval.macro_f1(metrics))
        smiles_drug_f1.append(float(metrics.loc['SMILES_drug', 'f1']))
        smiles_coformer_f1.append(float(metrics.loc['SMILES_coformer', 'f1']))

        log = extract_mod.RESOLUTION_LOG
        attempts = len(log)
        hits = sum(1 for _, ok in log if ok)
        rate = hits / attempts if attempts else 0.0
        hit_rates.append((attempts, hits, rate))
        print(f'\nrun {i + 1}: Macro-F1={macros[-1]:.4f}  '
              f'SMILES_drug f1={smiles_drug_f1[-1]:.4f}  SMILES_coformer f1={smiles_coformer_f1[-1]:.4f}  '
              f'resolution {hits}/{attempts} = {rate:.3f}')

    std = statistics.pstdev(macros) if len(macros) > 1 else 0.0
    print('\n=== summary ===')
    print(f'Macro-F1 runs       = {[round(m, 4) for m in macros]}')
    print(f'Macro-F1 mean       = {statistics.mean(macros):.4f}')
    print(f'Macro-F1 std(pop)   = {std:.4f}  min={min(macros):.4f} max={max(macros):.4f}')
    print(f'Macro-F1 baseline   = {base:.4f}')
    print(f'mean delta          = {statistics.mean(macros) - base:+.4f}')
    print(f'SMILES_drug f1      = {[round(x, 4) for x in smiles_drug_f1]}  mean={statistics.mean(smiles_drug_f1):.4f}')
    print(f'SMILES_coformer f1  = {[round(x, 4) for x in smiles_coformer_f1]}  mean={statistics.mean(smiles_coformer_f1):.4f}')
    print(f'resolution hit-rate = {[f"{h}/{a}={r:.3f}" for a, h, r in hit_rates]}')


if __name__ == '__main__':
    main()
