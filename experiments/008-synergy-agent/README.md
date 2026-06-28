# Experiment 008 — synergy-agent

## Scope

Port the proven table-aware nanomaterial extraction recipe (006 seltox) to the **synergy** domain — a new `extract.py` + `prompt.md` adapting the seltox extractor to synergy's 29-field schema, with gold-dtype-derived format normalization. No new technique.

## Goal / hypothesis

Beat the single-agent baseline on synergy by a wide margin, mirroring the seltox win (0.045→0.516). The published single-agent Macro-F1 is **0.080** (the lowest of all domains); it is recomputed over our frozen subset via `core.baseline.baseline_metrics` for the apples-to-apples comparison. Hypothesis: table-aware extraction + format normalization to the gold's per-column encodings recovers many fields the baseline scores ~0 on, lifting Macro-F1 well above baseline.

## Domain(s)

synergy (ai-chem/Synergy) — silver/metal nanoparticle + antibiotic antibacterial **synergy**: ZOI/MIC for the drug alone, the NP alone, and the drug+NP combination, plus FIC and fold-increase-in-activity.

## Base

`d8f681b0af5d79a91f4622cbf6c1d7ce923f845a`

## Result

<Per-field Macro-F1 table produced by `core.eval` on the frozen eval subset, alongside the baseline column. Reference `results.csv`.>

| Field | Baseline F1 | This experiment F1 | Δ   |
| ----- | ----------- | ------------------ | --- |
| ...   | ...         | ...                | ... |

**Macro-F1:** baseline `X.XXX` → this `Y.YYY` (Δ `+Z.ZZZ`)

## Conclusion

<Did the hypothesis hold? Decision: keep / discard / needs-followup.>
