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

Single-call `claude -p` agent (`claude-sonnet-4-6`, table-aware prompt + carried-forward micro-sign standardization) over the 11-paper frozen subset. Run with the 4-worker concurrent harness and the 900s timeout (3 large papers, 98k/93k/83k chars, had exceeded the old 300s timeout in the first attempt; fixed).

**Headline Macro-F1, 3 runs:** `[0.495, 0.5567, 0.4947]` → **mean 0.5155 ± 0.0291 (min 0.4947, max 0.5567)**. Baseline (recomputed over the same 11 papers) = **0.1787**. Mean delta = **+0.3368**. Even the worst run (0.4947) beats the baseline by +0.32.

Per-field F1 (representative run 1 vs baseline; full numbers in `results.csv`) — **every field beats baseline**, with the largest gains on fields the single-agent baseline scored 0.0 on:

| Field | Ours | Base | Δ | | Field | Ours | Base | Δ |
|---|--:|--:|--:|---|---|--:|--:|--:|
| np | 0.714 | 0.510 | +0.20 | | time_set_hours | 0.537 | 0.000 | **+0.54** |
| coating | 0.366 | 0.345 | +0.02 | | zeta_potential_mV | 0.559 | 0.141 | +0.42 |
| bacteria | 0.688 | 0.521 | +0.17 | | solvent_for_extract | 0.253 | 0.013 | +0.24 |
| mdr | 0.369 | 0.296 | +0.07 | | temperature_for_extract_C | 0.366 | 0.000 | **+0.37** |
| strain | 0.580 | 0.287 | +0.29 | | duration_preparing_extract_min | 0.286 | 0.000 | +0.29 |
| np_synthesis | 0.064 | 0.000 | +0.06 | | precursor_of_np | 0.470 | 0.284 | +0.19 |
| method | 0.682 | 0.485 | +0.20 | | concentration_of_precursor_mM | 0.561 | 0.045 | **+0.52** |
| mic_np_µg_ml | 0.553 | 0.324 | +0.23 | | hydrodynamic_diameter_nm | 0.529 | 0.106 | +0.42 |
| concentration | 0.682 | 0.000 | **+0.68** | | ph_during_synthesis | 0.623 | 0.000 | **+0.62** |
| zoi_np_mm | 0.643 | 0.050 | **+0.59** | | np_size_min/max/avg_nm | 0.39/0.39/0.45 | low | +0.3 |
| shape | 0.634 | 0.325 | +0.31 | | | | | |

## Conclusion

**Keep — seltox baseline beaten decisively. Third won domain.** Mean Macro-F1 **0.5155 ± 0.029 vs 0.1787 (+0.337)**, every field improved, even the worst run clearing baseline by +0.32. The nanozymes table-aware recipe transferred cleanly to a different nanomaterials schema (silver-NP antimicrobial activity) with no new technique — strong evidence the approach generalizes. Largest wins are the synthesis/assay-condition fields the baseline missed entirely (`concentration`, `ph_during_synthesis`, `time_set_hours`, `temperature_for_extract_C`, `concentration_of_precursor_mM`) plus the antimicrobial readouts (`zoi_np_mm`, `mic_np_µg_ml`). Weakest: `np_synthesis` (0.06 — free-text synthesis descriptions rarely string-match) and `coating` (0.37). Operational note: surfaced + fixed two infra issues — the 300s→900s timeout (large papers) and 4× concurrency (speed) — both now in `core`.
