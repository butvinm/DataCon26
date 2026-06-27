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

### Not yet ported

`magnetic` and `seltox` are scored by ChemX against a fixed article list (`src/<ds>_articles.npy`); those files must be added before either is scored faithfully.

## Setup

```
python -m venv .venv && .venv/bin/pip install -r requirements.txt
```
