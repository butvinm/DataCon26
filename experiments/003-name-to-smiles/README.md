# Experiment 003 — name-to-smiles (cocrystals)

## Scope

Take 001's baseline agent and add a deterministic post-processing step in `extract()`: for each extracted row, resolve `name_drug` and `name_coformer` to SMILES via a PubChem name lookup (PUG-REST), then RDKit-canonicalize (reuse `core.eval.canon_smiles`), filling `SMILES_drug` / `SMILES_coformer`. Only resolve when the name is present (not `NOT_DETECTED`); on lookup failure leave `NOT_DETECTED`; cache lookups. Prompt and model (`claude-sonnet-4-6`) otherwise identical to 001. Motivated by 002's finding: gold SMILES are figure-sourced, so the text-only agent never emits them — but it extracts names well, and a named compound can be resolved to its structure.

## Goal / hypothesis

Move `SMILES_drug` / `SMILES_coformer` F1 off 0.0 (001/002: 0.000 / 0.000) and push mean Macro-F1 **above the 0.345 baseline** — the first real attempt to beat it. Back-of-envelope: both SMILES fields at ~0.4 lifts Macro-F1 from ~0.325 to ~0.43. Result must clear the measured ±0.001 noise band.

## Domain(s)

cocrystals (same 9-paper frozen subset, `core/subsets/cocrystals.json`).

## Base

`8ac12cbc67212ee64782ce344d6bae3f41f313f2`

## Result

<SMILES_drug / SMILES_coformer F1 before (001/002 = 0.0) vs after resolution; full per-field table vs baseline; Macro-F1 mean ± spread over 3 runs vs baseline 0.345; reference `results.csv`>

## Conclusion

<did name→SMILES resolution move the SMILES fields? did mean Macro-F1 beat 0.345 beyond noise? resolution hit-rate (how many names resolved)? keep / discard / needs-followup; what 004 should try>
