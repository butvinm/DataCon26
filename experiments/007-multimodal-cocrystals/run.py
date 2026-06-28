"""Driver for experiment 007 — multimodal-cocrystals (cocrystals).

Runs the vision-augmented extractor over the 9 frozen cocrystals papers via
core.harness, THREE times (the agent is nondeterministic). The custom loader
returns {'markdown', 'image_dir'} so extract() can both read the text and grant
the agent Read access to the rendered page PNGs. Saves results.csv from run 1,
and reports per run: Macro-F1, SMILES_drug / SMILES_coformer / name_cocrystal
per-field F1, the vision-SMILES read-rate (agent produced a canonicalizable
SMILES off a figure) and the PubChem fallback hit-rate. Prints the 3-run Macro-F1
mean +/- spread vs 003's text-only 0.478 and the ChemX subset baseline (0.345),
plus the vision cost overhead (core.agent usage totals).
"""

import statistics
from pathlib import Path

import core.agent
import core.baseline
import core.data
import core.eval
import core.harness
import core.papers

import extract as extract_mod
from extract import extract

RESULTS_CSV = str(Path(__file__).resolve().parent / 'results.csv')
N_RUNS = 3
BASELINE_003 = 0.478


def loader(article):
    md = core.papers.load_paper(article)
    img_dir = core.papers.render_pages(article)
    return {'markdown': md, 'image_dir': str(img_dir)}


def main() -> None:
    df_gold = core.data.prepare_gold(
        'cocrystals',
        core.data.load_gold('cocrystals', local_path='tests/fixtures/cocrystals_gold.csv'),
    )
    subset = core.data.eval_subset('cocrystals', df_gold)

    base = core.eval.macro_f1(core.baseline.baseline_metrics('cocrystals', df_gold, subset))

    core.agent.reset_usage()

    macros = []
    smiles_drug_f1 = []
    smiles_coformer_f1 = []
    name_cocrystal_f1 = []
    fallback_rates = []
    vision_rates = []

    for i in range(N_RUNS):
        extract_mod.RESOLUTION_LOG.clear()
        extract_mod.VISION_SMILES_LOG.clear()
        metrics, preds = core.harness.run(extract, 'cocrystals', df_gold, loader, articles=subset)

        if i == 0:
            core.harness.write_results(metrics, RESULTS_CSV)
            print('\n=== per-field metrics (run 1, representative) ===')
            print(metrics.to_string())

        macros.append(core.eval.macro_f1(metrics))
        smiles_drug_f1.append(float(metrics.loc['SMILES_drug', 'f1']))
        smiles_coformer_f1.append(float(metrics.loc['SMILES_coformer', 'f1']))
        name_cocrystal_f1.append(float(metrics.loc['name_cocrystal', 'f1']))

        flog = extract_mod.RESOLUTION_LOG
        fa = len(flog)
        fh = sum(1 for _, ok in flog if ok)
        fallback_rates.append((fa, fh, fh / fa if fa else 0.0))

        vlog = extract_mod.VISION_SMILES_LOG
        va = len(vlog)
        vh = sum(1 for _, ok in vlog if ok)
        vision_rates.append((va, vh, vh / va if va else 0.0))

        print(f'\nrun {i + 1}: Macro-F1={macros[-1]:.4f}  '
              f'SMILES_drug f1={smiles_drug_f1[-1]:.4f}  SMILES_coformer f1={smiles_coformer_f1[-1]:.4f}  '
              f'name_cocrystal f1={name_cocrystal_f1[-1]:.4f}')
        print(f'        vision-SMILES read {vh}/{va} = {vision_rates[-1][2]:.3f}  '
              f'PubChem fallback {fh}/{fa} = {fallback_rates[-1][2]:.3f}')

    usage = core.agent.usage_totals()
    std = statistics.pstdev(macros) if len(macros) > 1 else 0.0

    print('\n=== summary ===')
    print(f'Macro-F1 runs        = {[round(m, 4) for m in macros]}')
    print(f'Macro-F1 mean        = {statistics.mean(macros):.4f}')
    print(f'Macro-F1 std(pop)    = {std:.4f}  min={min(macros):.4f} max={max(macros):.4f}')
    print(f'003 text-only        = {BASELINE_003:.4f}  (the bar to beat)')
    print(f'ChemX baseline       = {base:.4f}')
    print(f'delta vs 003         = {statistics.mean(macros) - BASELINE_003:+.4f}')
    print(f'delta vs baseline    = {statistics.mean(macros) - base:+.4f}')
    print(f'SMILES_drug f1       = {[round(x, 4) for x in smiles_drug_f1]}  mean={statistics.mean(smiles_drug_f1):.4f}  (003: 0.444)')
    print(f'SMILES_coformer f1   = {[round(x, 4) for x in smiles_coformer_f1]}  mean={statistics.mean(smiles_coformer_f1):.4f}  (003: 0.625)')
    print(f'name_cocrystal f1    = {[round(x, 4) for x in name_cocrystal_f1]}  mean={statistics.mean(name_cocrystal_f1):.4f}  (003: 0.485)')
    print(f'vision-SMILES read   = {[f"{h}/{a}={r:.3f}" for a, h, r in vision_rates]}')
    print(f'PubChem fallback     = {[f"{h}/{a}={r:.3f}" for a, h, r in fallback_rates]}')

    print('\n=== vision cost (core.agent usage over all 3 runs) ===')
    calls = usage['calls']
    print(f'calls                = {calls}')
    print(f'total_cost_usd       = {usage["cost_usd"]:.4f}  (equiv pay-per-token; actual spend is flat subscription)')
    print(f'per-call cost        = {usage["cost_usd"] / calls if calls else 0.0:.4f}')
    print(f'input_tokens         = {usage["input_tokens"]}')
    print(f'output_tokens        = {usage["output_tokens"]}')
    print(f'cache_read_tokens    = {usage["cache_read_tokens"]}')
    print(f'duration_ms (sum)    = {usage["duration_ms"]}  (sums concurrent calls; not wall-clock)')


if __name__ == '__main__':
    main()
