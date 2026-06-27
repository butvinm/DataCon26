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

<per-field F1 (ours vs baseline) over the 19 papers; Macro-F1 mean ± spread over 3 runs vs baseline 0.2538; reference `results.csv`>

## Conclusion

<did the agent beat 0.2538 beyond noise? which fields drove/limited it (numeric/unit fields, table extraction)? keep / discard / needs-followup; what to try next>
