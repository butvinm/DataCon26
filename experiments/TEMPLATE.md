# Experiment NNN — <title>

> Copy this file to `experiments/NNN-slug/README.md` and fill every section. Scope / Goal / Domain(s) / Base are filled by the orchestrator before the run starts; Result / Conclusion are filled by the experiment subagent after the run.

## Scope

<One sentence: exactly what varies in this experiment.>

## Goal / hypothesis

<The specific metric expected to move, and against which baseline number. E.g. "Raise `smiles` F1 on benzimidazole above 0.0 (single-agent baseline) without dropping other fields.">

## Domain(s)

<Which ChemX dataset(s): e.g. Benzimidazoles.>

## Base

<`main` commit SHA this experiment forked from.>

## Result

<Per-field Macro-F1 table produced by `core.eval` on the frozen eval subset, alongside the baseline column. Reference `results.csv`.>

| Field | Baseline F1 | This experiment F1 | Δ   |
| ----- | ----------- | ------------------ | --- |
| ...   | ...         | ...                | ... |

**Macro-F1:** baseline `X.XXX` → this `Y.YYY` (Δ `+Z.ZZZ`)

## Conclusion

<Did the hypothesis hold? Decision: keep / discard / needs-followup. One or two sentences on why, and what to try next.>
