# Experiment 004 — nanozymes-agent (nanozymes)

## Scope

Port the 001-style hermetic `claude -p` agent to the **nanozymes** schema — 20 numeric/unit-heavy fields: `formula`, `activity`, `syngony`, `length`, `width`, `depth`, `surface`, `km_value`, `km_unit`, `vmax_value`, `vmax_unit`, `reaction_type`, `c_min`, `c_max`, `c_const`, `c_const_unit`, `ccat_value`, `ccat_unit`, `ph`, `temperature`. One `claude -p` call per paper returning JSON rows. name→SMILES does NOT apply (nanozymes use formulas, not SMILES). Emphasis: **table-aware extraction** — most values (kinetics km/vmax, concentrations, units) live in tables — and matching the gold's unit strings and number formats.

## Goal / hypothesis

Beat the single-agent baseline of **0.2538** recomputed over the 19-paper nanozymes subset (published full-set baseline 0.164). A win earns the **+10 both-directions bonus + 5/domain** and proves the system generalizes to the nanomaterials track. Run the eval 3 times; report mean ± spread vs 0.2538. (Different field profile from cocrystals — win is plausible but not guaranteed; the levers are table-aware prompting and unit/number-format alignment.)

## Domain(s)

nanozymes (19-paper frozen subset, `core/subsets/nanozymes.json`).

## Base

`6ed9c984dec52a3d12e712f947eea253ed672641`

## Result

Single-call `claude -p` agent (`claude-sonnet-4-6`, table-aware prompt) over the 19-paper frozen subset.

> **Re-measured after the NUL-byte fix** (`core/agent.py` now strips `\x00` before the `claude -p` call). The original run had embedded-NUL crashes on 6 of 19 papers — `core.harness` caught them so those papers contributed only misses, badly depressing the score (original 3-run mean was 0.408 ± 0.035). Numbers below are the corrected re-measurement.

**Headline Macro-F1, 3 runs:** `[0.6008, 0.5164, 0.5627]` → **mean 0.5600 ± 0.0345 (min 0.5164, max 0.6008)**. Baseline (recomputed over the same 19 papers) = **0.2538**. Mean delta = **+0.3062**. Even the worst run (0.5164) beats the baseline by +0.26.

Per-field F1 (representative run 1 vs baseline; full numbers in `results.csv`):

| Field      |  Ours |  Base |         Δ |     | Field         |  Ours |  Base |         Δ |
| ---------- | ----: | ----: | --------: | --- | ------------- | ----: | ----: | --------: |
| formula    | 0.729 | 0.459 | **+0.27** |     | c_min         | 0.329 | 0.183 |     +0.15 |
| activity   | 0.782 | 0.569 | **+0.21** |     | c_max         | 0.276 | 0.156 |     +0.12 |
| syngony    | 0.677 | 0.090 | **+0.59** |     | c_const       | 0.673 | 0.199 | **+0.47** |
| length     | 0.714 | 0.416 | **+0.30** |     | c_const_unit  | 0.673 | 0.216 | **+0.46** |
| width      | 0.729 | 0.318 | **+0.41** |     | ccat_value    | 0.579 | 0.197 | **+0.38** |
| depth      | 0.729 | 0.000 | **+0.73** |     | ccat_unit     | 0.158 | 0.045 |     +0.11 |
| surface    | 0.677 | 0.035 | **+0.64** |     | ph            | 0.742 | 0.420 | **+0.32** |
| km_value   | 0.729 | 0.438 | **+0.29** |     | temperature   | 0.677 | 0.000 | **+0.68** |
| km_unit    | 0.677 | 0.423 | **+0.25** |     | reaction_type | 0.782 | 0.382 | **+0.40** |
| vmax_value | 0.395 | 0.350 |     +0.05 |     | vmax_unit     | 0.289 | 0.180 |     +0.11 |

## Conclusion

**Keep — nanozymes baseline beaten decisively.** Mean Macro-F1 **0.560 ± 0.035 vs 0.2538 (+0.306)**, even the worst of 3 runs clearing the baseline by +0.26. Second won domain and the **nanomaterials** track → earns the +10 both-directions bonus + 5/domain.

What drove it: table-aware extraction recovered fields the single-agent baseline missed entirely — `temperature`/`depth` (0.00 → ~~0.7), `surface` (0.04 → 0.68), `syngony` (0.09 → 0.68), and the catalyst-condition fields `c_const`/`c_const_unit`/`ccat_value` (~~+0.4 each). Nearly every field improved. Weakest remaining: `vmax_value` (+0.05), `ccat_unit`, `c_max` — Vmax magnitudes/units vary a lot in how papers report them (per-mass vs per-concentration, scientific notation), so exact-string matching stays hard there; a `vmax`/units-normalization follow-up (005) is the obvious next lever, though nanozymes is already a comfortable win.

Variance is higher than cocrystals (±0.035 vs ±0.001) — expected given many extraction-sensitive numeric/unit fields — but the win is safe (worst run 0.516 ≫ 0.254).
