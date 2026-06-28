# Experiment 009 — cytotoxicity-agent

## Scope

Port the proven table-aware nanomaterial extraction recipe (006 seltox / 008 synergy) to the **cytotoxicity** domain — a new `extract.py` + `prompt.md` adapting the extractor to cytotoxicity's 21-field schema, with gold-dtype-derived format normalization. No new technique.

## Goal / hypothesis

Beat the single-agent baseline on cytotoxicity. Published Macro-F1 **0.182**; recomputed over our frozen 10-paper subset = **0.205** (the apples-to-apples number to beat) via `core.baseline.baseline_metrics`. Hypothesis: table-aware extraction + format normalization recovers fields the baseline scores low on, lifting Macro-F1 well above 0.205, mirroring the other nanomaterial wins.

## Domain(s)

cytotoxicity (ai-chem/Cytotox) — nanoparticle cytotoxicity against human/animal cell lines: material/shape/coating/synthesis, sizes & zeta, cell metadata, exposure time & concentration, assay + viability%.

## Base

`4af74a75e1b0c4c2cae5bcdac688ee0f1c44cd32`

## Result

<Per-field Macro-F1 table produced by `core.eval` on the frozen eval subset, alongside the baseline column. Reference `results.csv`.>

| Field | Baseline F1 | This experiment F1 | Δ   |
| ----- | ----------- | ------------------ | --- |
| ...   | ...         | ...                | ... |

**Macro-F1:** baseline `X.XXX` → this `Y.YYY` (Δ `+Z.ZZZ`)

## Conclusion

<Did the hypothesis hold? Decision: keep / discard / needs-followup.>
