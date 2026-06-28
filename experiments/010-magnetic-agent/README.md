# Experiment 010 — magnetic-agent

## Scope

Port the proven table-aware nanomaterial extraction recipe (006 seltox / 008 synergy / 009 cytotoxicity) to the **magnetic** (Nanomag) domain — a new `extract.py` + `prompt.md` adapting the extractor to magnetic's 24-field schema, with gold-dtype-derived format normalization. No new technique.

## Goal / hypothesis

Beat the single-agent baseline on magnetic. Published Macro-F1 **0.034** (the lowest of all domains); recomputed over our frozen 10-paper subset via `core.baseline.baseline_metrics`. Hypothesis: table-aware extraction + format normalization recovers the many numeric magnetic-property fields the baseline scores ~0 on, lifting Macro-F1 above the subset baseline. Magnetic is the hardest domain (24 dense physics fields), so the win may be smaller than the antimicrobial domains.

## Domain(s)

magnetic (ai-chem/Nanomag) — magnetic nanoparticles: core/shell composition & formula, sizes (hydro/XRD/TEM), SQUID magnetometry (saturation/remanent magnetization, coercivity, exchange bias, loop shifts), measurement conditions, hyperthermia SAR, MRI r1/r2. Scored against the reconstructed ChemX fixed article list; our subset is 10 sourced papers from it.

## Base

`876859b92f6198ee8b91da28e5333cbc7865313b`

## Result

<Per-field Macro-F1 table produced by `core.eval` on the frozen eval subset, alongside the baseline column. Reference `results.csv`.>

| Field | Baseline F1 | This experiment F1 | Δ   |
| ----- | ----------- | ------------------ | --- |
| ...   | ...         | ...                | ... |

**Macro-F1:** baseline `X.XXX` → this `Y.YYY` (Δ `+Z.ZZZ`)

## Conclusion

<Did the hypothesis hold? Decision: keep / discard / needs-followup.>
