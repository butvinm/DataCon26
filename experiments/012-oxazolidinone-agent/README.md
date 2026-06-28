# Experiment 012 — oxazolidinone-agent

## Scope

Port the benzimidazole (011) small-molecule MIC extractor to the **oxazolidinone** domain (identical 7-field schema) — a new `extract.py` + `prompt.md` with gold-dtype format normalization + RDKit SMILES canonicalization. No new technique.

## Goal / hypothesis

Beat the single-agent baseline on oxazolidinone. Published Macro-F1 **0.491** (the HIGHEST baseline of any domain); recomputed over our frozen 2-paper subset = 0.491 via `core.baseline.baseline_metrics`. Hypothesis is weak by design: this is the hardest baseline to beat (already strong) on only 2 sourceable OA papers, so a loss is plausible. We run it for completeness/honesty — measure whether the table-aware + format-norm recipe at least matches, and document where the strong baseline already wins.

## Domain(s)

oxazolidinone (ai-chem/Oxazolidinones) — oxazolidinone antibiotics: compound_id, smiles, target_type/relation/value/units (MIC), bacteria. Same schema as benzimidazole. Only 2 OA papers are sourceable.

## Base

`a0762d32e3f966dbc6be89057fe6e66fda3f4b88`

## Result

<Per-field Macro-F1 table produced by `core.eval` on the frozen eval subset, alongside the baseline column. Reference `results.csv`.>

| Field | Baseline F1 | This experiment F1 | Δ   |
| ----- | ----------- | ------------------ | --- |
| ...   | ...         | ...                | ... |

**Macro-F1:** baseline `X.XXX` → this `Y.YYY` (Δ `+Z.ZZZ`)

## Conclusion

<Did the hypothesis hold? Decision: keep / discard / needs-followup.>
