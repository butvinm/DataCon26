# Experiment 005 — standardize-output (nanozymes)

## Scope

Take 004's nanozymes agent and add a deterministic **representation-standardization** post-step in `extract()`: normalize predicted **unit** strings (Unicode micro-sign `µ`/`μ`/`u`, case, whitespace) toward ChemX's gold convention, and canonicalize **numeric** formats (trailing zeros, decimal separator, simple scientific notation) — to recover exact-string matches that fail only on *representation*, not meaning. **Explicitly no categorical meaning-mapping / no guessing gold wordings** (that would overfit the answer key). Inspired by the DataCon День-4 lecture on data standardization.

## Goal / hypothesis

Lift the weak unit/numeric fields (`vmax_value`, `vmax_unit`, `km_unit`, `c_const_unit`, `ccat_unit`, `c_max`) and overall Macro-F1 above the current 004 result (**0.560 ± 0.035**) over the 19-paper subset (baseline 0.2538) — by recovering matches lost purely to representation differences. **Diagnostic-first:** inspect actual prediction-vs-gold mismatches to classify representation-diff (fixable) vs genuine extraction error (not fixable), and implement only normalizations justified by that inspection.

## Domain(s)

nanozymes (19-paper frozen subset, `core/subsets/nanozymes.json`).

## Base

`c6590fd7652b00675db3e7f2647833130a2f21f1`

## Result

<3-run mean ± spread Macro-F1 vs 004's 0.560 and baseline 0.2538; per weak-field before/after; AND an honest breakdown of how much gain is representation-normalization vs would-be-overfitting; reference `results.csv`>

## Conclusion

<did principled standardization lift the fields? is the gain legitimate (true-equivalence representation fixes) or does any rule risk fitting gold conventions? keep / discard / needs-followup>
