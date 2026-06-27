"""Driver for experiment 005 — standardize-output (nanozymes).

Isolates the effect of the representation-standardization post-step from agent
noise. For each of N runs it calls the 004 agent over the 19 frozen papers and
SAVES the raw parsed rows (preds/run{r}/{article}.json), then scores the SAME
saved output two ways via core.eval:

  - raw  : 004 numeric-normalization only          (reproduces experiment 004)
  - std  : 004 normalization + standardize_row      (experiment 005)

Because both variants score identical LLM output, the per-run (std - raw) delta
is attributable to standardization alone, with agent nondeterminism removed.
results.csv is written from the std representative run (run 1).

Usage:
  PYTHONPATH=. python experiments/005-standardize-output/run.py [N_RUNS]
  PYTHONPATH=. python experiments/005-standardize-output/run.py --rescore   # no LLM; re-score saved preds
"""

import json
import statistics
import sys
from pathlib import Path

import pandas as pd

import core.baseline
import core.data
import core.eval
import core.harness
import core.papers

from extract import KEYS, agent_rows, norm004_row, standardize_row

DOMAIN = 'nanozymes'
HERE = Path(__file__).resolve().parent
PREDS_DIR = HERE / 'preds'
RESULTS_CSV = str(HERE / 'results.csv')

BASELINE_PUBLISHED = 0.2538


def _df_from_rows(rows_by_article: dict[str, list[dict]], transform) -> pd.DataFrame:
    """Build a tagged, normalize_pred'd prediction frame from saved raw rows."""
    cols = KEYS
    out = []
    for article, rows in rows_by_article.items():
        for raw in rows:
            tagged = transform(raw)
            tagged = {c: tagged.get(c) for c in cols}
            tagged['pdf'] = article
            out.append(tagged)
    df = pd.DataFrame(out, columns=cols + ['pdf']) if out else pd.DataFrame(columns=cols + ['pdf'])
    return core.eval.normalize_pred(DOMAIN, df)


def _score(rows_by_article, transform, df_gold, subset):
    df_pred = _df_from_rows(rows_by_article, transform)
    metrics = core.eval.score(DOMAIN, df_gold, df_pred, subset)
    return metrics, core.eval.macro_f1(metrics)


def _collect(subset, loader, run_dir: Path) -> dict[str, list[dict]]:
    """Run the agent over the subset, saving raw rows per article. Resumes from
    any already-saved article files so an interrupted run is cheap to finish."""
    run_dir.mkdir(parents=True, exist_ok=True)
    rows_by_article = {}
    for article in subset:
        fp = run_dir / f'{article}.json'
        if fp.exists():
            rows_by_article[article] = json.loads(fp.read_text())
            continue
        try:
            rows = agent_rows(loader(article), DOMAIN)
        except Exception as e:
            print(f'[run] agent failed for {article}: {e}')
            rows = []
        fp.write_text(json.dumps(rows, ensure_ascii=False, indent=2))
        rows_by_article[article] = rows
        print(f'[run] {article}: {len(rows)} rows')
    return rows_by_article


def _load_saved(run_dir: Path, subset) -> dict[str, list[dict]]:
    return {
        a: json.loads((run_dir / f'{a}.json').read_text())
        for a in subset if (run_dir / f'{a}.json').exists()
    }


def main() -> None:
    rescore = '--rescore' in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    n_runs = int(args[0]) if args else 3

    df_gold = core.data.prepare_gold(
        DOMAIN,
        core.data.load_gold(DOMAIN, local_path='tests/fixtures/nanozymes_gold.csv'),
    )
    subset = core.data.eval_subset(DOMAIN, df_gold)
    loader = core.papers.make_loader(df_gold)

    base = core.eval.macro_f1(core.baseline.baseline_metrics(DOMAIN, df_gold, subset))

    raw_macros, std_macros = [], []
    std_metrics_run1 = None
    run_dirs = sorted(PREDS_DIR.glob('run*')) if rescore else [PREDS_DIR / f'run{i + 1}' for i in range(n_runs)]

    for i, run_dir in enumerate(run_dirs):
        if rescore:
            rows_by_article = _load_saved(run_dir, subset)
            if not rows_by_article:
                continue
        else:
            rows_by_article = _collect(subset, loader, run_dir)

        raw_m, raw_f1 = _score(rows_by_article, norm004_row, df_gold, subset)
        std_m, std_f1 = _score(rows_by_article, lambda r: standardize_row(norm004_row(r)), df_gold, subset)
        raw_macros.append(raw_f1)
        std_macros.append(std_f1)
        if std_metrics_run1 is None:
            std_metrics_run1 = std_m
            raw_metrics_run1 = raw_m
            core.harness.write_results(std_m, RESULTS_CSV)
        print(f'{run_dir.name}: raw(004)={raw_f1:.4f}  std(005)={std_f1:.4f}  paired-delta={std_f1 - raw_f1:+.4f}')

    print('\n=== per-field F1 (representative run 1: raw -> std) ===')
    cmp = raw_metrics_run1[['f1']].rename(columns={'f1': 'raw_f1'})
    cmp['std_f1'] = std_metrics_run1['f1']
    cmp['delta'] = cmp['std_f1'] - cmp['raw_f1']
    print(cmp.round(3).to_string())

    def stats(xs):
        return statistics.mean(xs), (statistics.pstdev(xs) if len(xs) > 1 else 0.0)

    rm, rs = stats(raw_macros)
    sm, ss = stats(std_macros)
    pdeltas = [s - r for s, r in zip(std_macros, raw_macros)]
    print(f'\nruns raw(004)      = {[round(x, 4) for x in raw_macros]}')
    print(f'runs std(005)      = {[round(x, 4) for x in std_macros]}')
    print(f'Macro-F1 raw(004)  = {rm:.4f} +/- {rs:.4f}')
    print(f'Macro-F1 std(005)  = {sm:.4f} +/- {ss:.4f}')
    print(f'paired deltas      = {[round(x, 4) for x in pdeltas]}  (mean {statistics.mean(pdeltas):+.4f})')
    print(f'Macro-F1 baseline  = {base:.4f}  (published 0.2538)')
    print(f'std(005) vs base   = {sm - base:+.4f}')


if __name__ == '__main__':
    main()
