"""Parse the cached papers for a dataset's eval articles, freeze the subset to
those that parse, and report the single-agent baseline over that subset.

Assumes PDFs are already in core/cache/pdfs/ (run scripts.fetch_pdfs first, or
drop them in manually). Writes core/subsets/<dataset>.json (the frozen eval
subset). Run: .venv/bin/python -m scripts.prepare_papers --dataset cocrystals
"""

import argparse
import json
from pathlib import Path

from core import baseline, data, eval as evalmod, papers

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = {
    'cocrystals': ROOT / 'tests/fixtures/cocrystals_gold.csv',
    'nanozymes': ROOT / 'tests/fixtures/nanozymes_gold.csv',
    'magnetic': ROOT / 'tests/fixtures/magnetic_gold.csv',
    'seltox': ROOT / 'tests/fixtures/seltox_gold.csv',
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--dataset', default='cocrystals')
    ap.add_argument('--limit', type=int, default=None)
    args = ap.parse_args()
    ds = args.dataset

    df_gold = data.prepare_gold(ds, data.load_gold(ds, local_path=str(FIXTURE.get(ds)) if ds in FIXTURE else None))
    loader = papers.make_loader(df_gold)
    articles = data.eval_articles(ds, df_gold)
    if args.limit:
        articles = articles[:args.limit]

    ok = []
    for a in articles:
        try:
            md = loader(a)
            ok.append(a)
            print(f"OK   {a:14s} {len(md):>7d} chars")
        except Exception as e:
            print(f"FAIL {a:14s} {type(e).__name__}: {str(e)[:80]}")

    subdir = ROOT / 'core/subsets'
    subdir.mkdir(parents=True, exist_ok=True)
    (subdir / f'{ds}.json').write_text(json.dumps(sorted(ok), ensure_ascii=False, indent=2))
    print(f"\nFrozen subset: {len(ok)}/{len(articles)} articles -> core/subsets/{ds}.json")

    if ok:
        bm = baseline.baseline_metrics(ds, df_gold, ok)
        print(f"Single-agent baseline over this subset: Macro-F1 = {evalmod.macro_f1(bm):.4f}")


if __name__ == '__main__':
    main()
