# core — the frozen bench

Shared, frozen substrate every experiment is scored against. Import-only: experiments use it, never modify it (see `../CLAUDE.md`).

- `constants.py` — per-dataset scored columns + normalization rules, ported verbatim from ChemX.
- `eval.py` — the **only** scorer. Faithful port of ChemX `metric_calc.py`: per-article, column-wise multiset string matching, averaged over articles. Macro-F1 = mean per-field F1.
- `data.py` — load ChemX gold (local CSV or HuggingFace), prepare gold/predictions, select the frozen `eval_subset`.
- `harness.py` — run an experiment's `extract(paper, domain) -> rows` over the subset and score it. `paper_loader` is the open seam (PDF sourcing/parsing is experiment 001).

## Faithfulness is the point

`eval.py` reproduces the published ChemX numbers exactly — verified by:

```
.venv/bin/python -m scripts.validate_eval
```

which scores the vendored single-agent cocrystals predictions and matches `metrics/metrics_cocrystals_from_single_agent.csv` to ~1e-16 (Macro-F1 0.2956 ≈ published 0.296). Do not "improve" the scorer; any change invalidates comparability with the baseline.

### Known asymmetry (intentional)

Gold is normalized (commas→periods, RDKit-canonical SMILES, `NOT_DETECTED` fill); predictions are scored **raw**. This is ChemX's behavior and explains the baseline's `SMILES F1 = 0.0` — an agent that canonicalizes its own SMILES can win those fields.

### Fixed-article datasets (magnetic, seltox) — reconstructed exactly

`magnetic` and `seltox` are scored by ChemX against a fixed article list (`src/<ds>_articles.npy`), not all open-access papers. **Those npy files are not committed to the `ai-chem/ChemX` repo** (referenced by `LLM/src/metric_calc.py:188` but never published) **and are not in the HuggingFace datasets** (`ai-chem/Nanomag`, `ai-chem/SelTox` ship only the parquet `train` split — and their open-access article counts, 120 / 135, far exceed the npy sizes, so filtering gold can't reconstruct them). We **reconstructed the lists exactly**: the verbatim `MAGNETIC_ARTICLES` (58) and `SELTOX_ARTICLES` (65) from ChemX's `LLM/src/constants.py`, plus the 2 missing entries each — recovered from the `pdf` column of ChemX's published prediction logs `LLM/result/from_pdf/<ds>_result.csv`, whose 60 / 67 unique pdfs match the published metrics' averaging denominators. `data.eval_articles` returns these reconstructed 60 / 67 lists matched RAW against the lowercased gold/pred (exactly as ChemX matches the raw npy — mixed-case entries like `191_1-s2.0-S1319562X21007725-main.pdf` deliberately match nothing and only dilute the denominator), and `scripts.validate_eval --dataset magnetic|seltox` now **reproduces the published 0.034 / 0.045 per-field metrics EXACTLY** (max field diff ~2e-16, a STRICT pass that gates the exit code).

So our scorer's faithfulness now rests on all four EXACT validations (`cocrystals`, `nanozymes`, `magnetic`, `seltox`, all at 1e-6) plus the byte-identical algorithm. In practice magnetic/seltox experiments still score on our own sourced subset like every other domain, with the single-agent baseline recomputed on that same subset (see `baseline.py`), so the comparison stays apples-to-apples; the reconstructed npy list is what lets us also reproduce ChemX's headline numbers on the full fixed set.

## Setup

```
python -m venv .venv && .venv/bin/pip install -r requirements.txt
```
