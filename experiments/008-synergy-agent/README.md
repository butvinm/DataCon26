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

Single representative run over the frozen 13-paper subset (`results.csv`). Baseline recomputed over the same subset via `core.baseline.baseline_metrics` (subset baseline 0.076; the published full-set single-agent number is 0.080). The 3-run noise band was deliberately skipped: this delta (+0.306) is ~10× the seltox ±0.029 band, so a single run is decisive.

| Field | Baseline F1 | This exp F1 | Δ |
| --- | --- | --- | --- |
| NP | 0.107 | 0.483 | +0.376 |
| bacteria | 0.302 | 0.379 | +0.077 |
| strain | 0.094 | 0.127 | +0.032 |
| NP_synthesis | 0.031 | 0.123 | +0.092 |
| drug | 0.319 | 0.332 | +0.013 |
| drug_dose_µg_disk | 0.000 | 0.462 | +0.462 |
| NP_concentration_µg_ml | 0.051 | 0.264 | +0.213 |
| NP_size_min_nm | 0.141 | 0.207 | +0.067 |
| NP_size_max_nm | 0.000 | 0.207 | +0.207 |
| NP_size_avg_nm | 0.115 | 0.356 | +0.240 |
| shape | 0.261 | 0.381 | +0.120 |
| method | 0.279 | 0.481 | +0.202 |
| ZOI_drug_mm_or_MIC _µg_ml | 0.000 | 0.314 | +0.314 |
| error_ZOI_drug_mm_or_MIC_µg_ml | 0.000 | 0.429 | +0.429 |
| ZOI_NP_mm_or_MIC_np_µg_ml | 0.167 | 0.392 | +0.225 |
| error_ZOI_NP_mm_or_MIC_np_µg_ml | 0.023 | 0.452 | +0.428 |
| ZOI_drug_NP_mm_or_MIC_drug_NP_µg_ml | 0.115 | 0.394 | +0.279 |
| error_ZOI_drug_NP_mm_or_MIC_drug_NP_µg_ml | 0.046 | 0.429 | +0.383 |
| fold_increase_in_antibacterial_activity | 0.000 | 0.483 | +0.483 |
| zeta_potential_mV | 0.089 | 0.356 | +0.268 |
| MDR | 0.000 | 0.425 | +0.425 |
| FIC | 0.071 | 0.419 | +0.348 |
| effect | 0.000 | 0.416 | +0.416 |
| time_hr | 0.000 | 0.376 | +0.376 |
| coating_with_antimicrobial_peptide_polymers | 0.000 | 0.483 | +0.483 |
| combined_MIC | 0.000 | 0.483 | +0.483 |
| peptide_MIC | 0.000 | 0.483 | +0.483 |
| viability_% | 0.000 | 0.483 | +0.483 |
| viability_error | 0.000 | 0.483 | +0.483 |

**Macro-F1:** baseline `0.076` → this `0.383` (Δ `+0.306`)

## Conclusion

**KEEP — hypothesis confirmed, decisively.** The seltox/nanozymes table-aware recipe transferred to synergy with no new technique: Macro-F1 0.383 vs 0.076 baseline (+0.306), and **every one of the 29 fields beats baseline**. The win is concentrated exactly where predicted — 13 fields the single-agent baseline scored 0.0 on (drug_dose, NP_size_max, all four error columns, fold_increase, MDR, effect, time_hr, the peptide/coating/combined_MIC/viability block) are now ~0.4–0.48, recovered by reading the synergy tables cell-by-cell and normalizing to the gold's per-column float/text/flag encodings. Synergy is a **won domain** (4th overall). Known limiter: this run was at the experiment's base commit, *before* the core JSON-truncation fix (32k output budget) landed on main — at least one verbose paper truncated to `[]` and was counted as all-misses, so the true score is a slight underestimate; re-running on a base that includes the fix would lift it further. Carry forward unchanged.
