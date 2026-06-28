# Experiment 011 — benzimidazole-agent

## Scope

Port the table-aware extraction recipe to the **benzimidazole** small-molecule domain — a new `extract.py` + `prompt.md` for benzimidazole's 7-field MIC schema, combining table-aware extraction of the antibacterial target fields with RDKit SMILES canonicalization (the cocrystals 002/003 lever) for the `smiles` field.

## Goal / hypothesis

Beat the single-agent baseline on benzimidazole. Published Macro-F1 **0.217**; recomputed over our frozen 6-paper subset = **0.270** (the number to beat) via `core.baseline.baseline_metrics`. Hypothesis: reading the MIC/activity tables cell-by-cell (compound × bacterium) plus RDKit-canonicalizing any text-printed SMILES lifts Macro-F1 above 0.270. Unlike the nanomaterial domains this is a small-molecule set with a scored `smiles` field (gold is RDKit-canonicalized, predictions scored raw — so canonicalizing our SMILES is the free-points lever cocrystals proved).

## Domain(s)

benzimidazole (ai-chem/Benzimidazoles) — benzimidazole derivatives tested for antibacterial activity: compound_id, smiles, target_type/relation/value/units (MIC etc.), bacteria.

## Base

`944123c8e2ba6559f054c3868513199882a1de7d`

## Result

<Per-field Macro-F1 table produced by `core.eval` on the frozen eval subset, alongside the baseline column. Reference `results.csv`.>

| Field | Baseline F1 | This experiment F1 | Δ   |
| ----- | ----------- | ------------------ | --- |
| ...   | ...         | ...                | ... |

**Macro-F1:** baseline `X.XXX` → this `Y.YYY` (Δ `+Z.ZZZ`)

## Conclusion

<Did the hypothesis hold? Decision: keep / discard / needs-followup.>
