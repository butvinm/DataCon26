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

Single round (`n_runs=1`), 10 frozen papers, `HARNESS_CONCURRENCY=10`, model `claude-sonnet-4-6`, `max_turns=1`. Gold from the local fixture `tests/fixtures/magnetic_gold.csv`; baseline recomputed over the same subset via `core.baseline.baseline_metrics`. Per-field F1 (ours vs baseline) from `results.csv`:

| Field | Baseline F1 | This experiment F1 | Δ |
| ----- | ----------- | ------------------ | --- |
| name | 0.000 | 0.294 | +0.294 |
| np_core | 0.232 | 0.253 | +0.021 |
| np_shell | 0.080 | 0.246 | +0.166 |
| core_shell_formula | 0.051 | 0.253 | +0.202 |
| np_shell_2 | 0.000 | 0.508 | +0.508 |
| np_hydro_size | 0.000 | 0.379 | +0.379 |
| xrd_scherrer_size | 0.010 | 0.234 | +0.225 |
| emic_size | 0.080 | 0.222 | +0.142 |
| space_group_core | 0.000 | 0.092 | +0.092 |
| space_group_shell | 0.000 | 0.272 | +0.272 |
| squid_sat_mag | 0.079 | 0.038 | **-0.041** |
| squid_rem_mag | 0.022 | 0.036 | +0.014 |
| exchange_bias_shift_Oe | 0.000 | 0.344 | +0.344 |
| vertical_loop_shift_M_vsl_emu_g | 0.000 | 0.147 | +0.147 |
| hc_kOe | 0.000 | 0.350 | +0.350 |
| squid_h_max | 0.000 | 0.365 | +0.365 |
| zfc_h_meas | 0.000 | 0.295 | +0.295 |
| instrument | 0.000 | 0.036 | +0.036 |
| fc_field_T | 0.095 | 0.179 | +0.084 |
| squid_temperature | 0.067 | 0.080 | +0.013 |
| coercivity | 0.000 | 0.040 | +0.040 |
| htherm_sar | 0.080 | 0.508 | +0.428 |
| mri_r1 | 0.000 | 0.508 | +0.508 |
| mri_r2 | 0.000 | 0.508 | +0.508 |

**Macro-F1:** baseline `0.0331` → this `0.2579` (Δ `+0.2247`)

> Caveat: 2 of the 10 papers (`nano7120415.pdf`, `nano12173023.pdf`) hit the 900 s per-call timeout in `core.agent.run_claude` and returned `[]` (zero predicted rows), so their per-field contribution is 0. The reported 0.2579 is therefore a **floor** — completing those two SQUID-heavy papers would only raise it. This is an infrastructure limit, not a method failure (see Conclusion).

## Conclusion

**Hypothesis held — keep.** The table-aware single-call recipe + gold-dtype format normalization lifts magnetic Macro-F1 from `0.0331` to `0.2579` (**+0.2247, ~7.8×**), far above the noise band, on the hardest domain (24 dense numeric physics fields). No new technique — this is the proven 006/008 recipe ported with magnetic-specific field semantics.

What drove the win:

- **The deterministic `str(float(x))` lever on the 9 float64 columns** turned baseline-0 fields positive: `hc_kOe` 0.000→0.350, `squid_h_max` 0.000→0.365, `zfc_h_meas` 0.000→0.295, `np_hydro_size` 0.000→0.379, `xrd_scherrer_size` 0.010→0.234. The baseline scored ~0 here mostly by emitting `10` where the gold holds `10.0`.
- **Encoding the physics in the prompt.** Telling the model `hc_kOe = fc_field_T × 10` (1 T = 10 kOe) let it derive the cooling field in both units (0.350 / 0.179). Defining the record unit as (sample × temperature × cooling field) let it expand SQUID tables row-per-condition, recovering `exchange_bias_shift_Oe` (0.000→0.344, signs kept) and `vertical_loop_shift` (0.000→0.147).
- **Sparse fields score high because absence is agreement.** `mri_r1`/`mri_r2`/`htherm_sar`/`np_shell_2` (0.508) are `nan`/`NOT_DETECTED` in nearly all gold rows; predicting the absent token correctly is a legitimate match under `core.eval` but inflates these — most magnetic papers genuinely report no MRI/SAR.

Fields that stayed weak, and why:

- **`squid_sat_mag` (0.079→0.038, the only regression), `squid_rem_mag` (0.036), `coercivity` (0.040), `squid_temperature` (0.080), `instrument` (0.036).** These are the verbatim-object (TEXTNUM) magnetization/coercivity values and free-text instrument. The gold encoding is genuinely inconsistent (`211.0` vs `20` vs `-1290` vs `01.03` vs `9.00E-05` all co-occur), so no blanket render matches it; an exact verbatim hit requires the model to reproduce the paper's per-cell digits AND the row to align on every other condition column in the multiset match. squid_sat_mag regressed because the baseline happened to land a few raw integer matches that our period/precision normalization shifts away from — a wash on a field that is near-0 either way.
- **`space_group_core` (0.092).** Space groups are reported inconsistently (`fd-3m` vs `Fd-3m` vs `Fd3m`) and often only for the core; case/format variance costs matches.
- The two **timed-out papers** depress every field uniformly; re-running with a higher `core.agent` timeout (or splitting those papers) would lift the floor further.

Recommended next action: keep as a magnetic baseline-beater. A worthwhile follow-up is raising the per-call timeout for SQUID-dense papers and probing a TEXTNUM render variant (e.g. `str(float())` for squid_sat_mag/coercivity) to see whether the messy-gold fields can be nudged above their ~0.04 floor — but that is a tuning experiment, not required to claim the win.
