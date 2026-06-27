# Experiment 002 — smiles-canon (cocrystals)

## Scope

Take experiment 001's baseline agent and add exactly ONE change: RDKit-canonicalize the predicted SMILES (`SMILES_drug`, `SMILES_coformer`) inside `extract()` before returning. Everything else (prompt, model, single hermetic `claude -p` call) is identical to 001. Rationale: `core.eval` canonicalizes gold SMILES but matches predictions raw, so canonical predictions can finally match.

## Goal / hypothesis

Lift `SMILES_drug` / `SMILES_coformer` F1 above 0.0 (001/baseline: 0.000 / 0.000–0.111) and raise overall Macro-F1 **above the 0.345 single-agent baseline** — the first real attempt to beat it. The result must clear run-to-run noise to count: run the eval **3 times** and report **mean ± spread** of Macro-F1, not a single run.

## Domain(s)

cocrystals (same 9-paper frozen subset, `core/subsets/cocrystals.json`).

## Base

`9fce00b81085b314095db5897063842463cae188`

## Result

<per-field Macro-F1 (ours vs baseline) over the 9 papers, AND Macro-F1 mean ± spread over 3 runs; reference `results.csv`>

## Conclusion

<did canonicalization lift the SMILES fields? did mean Macro-F1 beat 0.345 beyond noise? keep / discard / needs-followup>
