"""Measure real claude -p cost / tokens / time for the extraction agent.

Runs the shipped extractor over a domain's frozen subset (concurrently, via the
harness) and reports the usage accumulated by core.agent. The cost is claude -p's
EQUIVALENT pay-per-token figure (`total_cost_usd`), not actual subscription billing.
Run: .venv/bin/python -m scripts.measure_cost [--dataset cocrystals]
"""

import argparse
import time

from core import agent, data, harness, papers
import solution

FIXTURE = {
    'cocrystals': 'tests/fixtures/cocrystals_gold.csv',
    'nanozymes': 'tests/fixtures/nanozymes_gold.csv',
    'seltox': 'tests/fixtures/seltox_gold.csv',
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--dataset', default='cocrystals')
    args = ap.parse_args()
    ds = args.dataset

    gold = data.prepare_gold(ds, data.load_gold(ds, local_path=FIXTURE[ds]))
    subset = data.eval_subset(ds, gold)
    loader = papers.make_loader(gold)

    agent.reset_usage()
    t0 = time.time()
    metrics, preds = harness.run(solution.extract, ds, gold, loader, subset)
    wall = time.time() - t0
    u = agent.usage_totals()

    n_papers = len(subset)
    calls = u['calls'] or 1
    print(f"\n=== {ds}: {n_papers} papers, {u['calls']} claude -p calls (concurrent) ===")
    print(f"wall-clock:        {wall:6.1f} s  ({wall / n_papers:.1f} s/paper at this concurrency)")
    print(f"sum call duration: {u['duration_ms'] / 1000:6.1f} s  ({u['duration_ms'] / 1000 / calls:.1f} s/call)")
    print(f"input tokens:      {u['input_tokens']:>10,}  ({u['input_tokens'] // calls:,}/call)")
    print(f"output tokens:     {u['output_tokens']:>10,}  ({u['output_tokens'] // calls:,}/call)")
    print(f"cache-read tokens: {u['cache_read_tokens']:>10,}")
    print(f"equiv API cost:    ${u['cost_usd']:8.4f}  (${u['cost_usd'] / n_papers:.4f}/paper)")
    print(f"macro-F1 (sanity): {metrics['f1'].mean():.4f}")


if __name__ == '__main__':
    main()
