# Experiment 006 — seltox-agent (seltox)

## Scope

Port the table-aware nanozymes-style hermetic `claude -p` agent to the **seltox** schema — 23 fields for silver-nanoparticle antimicrobial activity (`np`, `coating`, `bacteria`, `mdr`, `strain`, `np_synthesis`, `method`, `mic_np_µg_ml`, `concentration`, `zoi_np_mm`, `np_size_min_nm`, `np_size_max_nm`, `np_size_avg_nm`, `shape`, `time_set_hours`, `zeta_potential_mV`, `solvent_for_extract`, `temperature_for_extract_C`, `duration_preparing_extract_min`, `precursor_of_np`, `concentration_of_precursor_mM`, `hydrodynamic_diameter_nm`, `ph_during_synthesis`). One `claude -p` call/paper → JSON rows. No name→SMILES (nanoparticles, not molecules). Carry forward the 005 micro-sign standardization (`µ` U+00B5 → `μ` U+03BC on unit fields — free, monotonic-safe). Emphasis: table-aware extraction of MIC/ZOI antimicrobial tables, NP sizes, and synthesis conditions; match gold unit/number formats.

## Goal / hypothesis

Beat the seltox single-agent baseline of **0.1787** recomputed over the 11-paper subset (published full-set baseline 0.045). A win earns **+5/domain** (third won domain). Run the eval 3 times; report mean ± spread vs 0.1787. (Sparser, harder schema than nanozymes — win likely but less certain.)

## Domain(s)

seltox (11-paper frozen subset, `core/subsets/seltox.json`).

## Base

`f458a7e40a83b13fc3b9f3de454f173da9008ca7`

## Result

<per-field F1 (ours vs baseline) over the 11 papers; Macro-F1 mean ± spread over 3 runs vs baseline 0.1787; reference `results.csv`>

## Conclusion

<did the agent beat 0.1787 beyond noise? strongest/weakest fields? keep / discard / needs-followup>
