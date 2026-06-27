# Experiment 001 — baseline-agent (cocrystals)

## Scope

A single hermetic `claude -p` call (via `core.agent.run_claude`) that takes a paper's docling markdown and returns JSON rows for the cocrystals schema — no SMILES canonicalization, no special tricks. Mirrors ChemX's single-agent approach to establish our own honest starting point on our stack (docling parsing + model + harness).

## Goal / hypothesis

Reliably produce schema-valid rows from `claude -p` and measure our starting Macro-F1 over the 9 frozen cocrystals papers. Reference: single-agent baseline recomputed over the same 9 papers = **0.345**. Not required to beat it yet — this establishes the number 002+ improves on, and proves the structured-output path works end-to-end.

## Domain(s)

cocrystals (9-paper frozen subset, `core/subsets/cocrystals.json`).

## Base

`6d94e088e81b98a52dca96a133066c39902c0b46`

## Result

<per-field Macro-F1 table vs baseline over the 9 papers, produced by `core.eval` via `core.harness`; reference `results.csv`>

## Conclusion

<did the structured-output path work? what is our baseline number vs 0.345? keep / discard / needs-followup>
