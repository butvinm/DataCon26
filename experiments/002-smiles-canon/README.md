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

Per-field F1 over the 9-paper frozen subset (ours = representative run 1, written to `results.csv`; baseline = `core.baseline.baseline_metrics` ChemX single-agent):

| Field                   | Ours F1   | Baseline F1 |
| ----------------------- | --------- | ----------- |
| name_cocrystal          | 0.504     | 0.726       |
| ratio_cocrystal         | 0.519     | 0.615       |
| name_drug               | 0.519     | 0.630       |
| **SMILES_drug**         | **0.000** | **0.000**   |
| name_coformer           | 0.630     | 0.222       |
| **SMILES_coformer**     | **0.000** | **0.111**   |
| photostability_change   | 0.111     | 0.111       |

Headline Macro-F1, 3 runs (nondeterministic agent, same 9 papers each): `[0.3259, 0.3238, 0.3259]` → **mean 0.3252, std(pop) 0.0010, min 0.3238, max 0.3259**. Baseline (recomputed) = **0.3450**. Mean delta = **−0.0198**, i.e. *below* baseline and outside the ±0.001 run-to-run band.

The two SMILES fields did **not** move off 0.0 (SMILES_coformer was actually 0.111 for the ChemX baseline and 0.0 for us). Because canonicalization only ever rewrites the two SMILES strings and the model emits `NOT_DETECTED` for every one of them, canonicalization changes *nothing* measurable — 002 is statistically identical to 001.

### Why SMILES stayed at 0.0 (diagnosed concretely)

Not a canon bug: `core.eval.canon_smiles('OC(=O)C') → 'CC(=O)O'` and it leaves `'NOT_DETECTED'` unchanged — the chain works. Side-by-side on `teraoka2019` and `xie2024` (papers that HAVE gold drug SMILES):

- **Gold** `SMILES_drug`/`SMILES_coformer` are real canonical SMILES (e.g. furosemide `NS(=O)(=O)c1cc(C(=O)O)c(NCc2ccco2)cc1Cl`, urea `NC(N)=O`, ligustrazine `Cc1nc(C)c(C)nc1C`).
- **Model** emits `SMILES_drug = 'NOT_DETECTED'` and `SMILES_coformer = 'NOT_DETECTED'` for *every* row; canon of `NOT_DETECTED` is `NOT_DETECTED`.
- Result: each `NOT_DETECTED` prediction is an fp, each gold SMILES an fn → F1 = 0.0 (matching the metrics' fp≈2.56 / fn≈2.44, all unmatched).

Root cause is a **prompt-vs-gold sourcing mismatch**, not rendering. Every gold SMILES has `_origin ∈ {chart 1, figure 1, scheme 1, figure 7}` — annotators derived them from **structure figures**. The prompt explicitly forbids exactly that: *"only if it is explicitly given as text in the paper. Do NOT invent or derive SMILES from a structure figure."* And none of the 9 subset papers contain SMILES as text (verified: zero SMILES-like tokens in any markdown). So a compliant model can only output `NOT_DETECTED`, and there is nothing for canonicalization to bite on. The premise of the experiment — that the model emits correct-but-differently-rendered SMILES — is false for this subset.

## Conclusion

**Hypothesis falsified. Discard the change as a SMILES lever.** Canonicalization did *not* lift `SMILES_drug`/`SMILES_coformer` off 0.0, and mean Macro-F1 (0.3252 ± 0.0010) did *not* beat the 0.345 baseline — it sits ~0.02 below it, beyond the noise band. Canonicalization is harmless (a no-op here) and correct in principle, so it costs nothing to keep, but on this subset it buys nothing: the model never produces a SMILES to canonicalize.

The real blocker is **figure-sourced gold SMILES vs a text-only prompt**. To move the SMILES fields, **003 should attack the sourcing gap**, e.g.: (a) relax the prompt to let the agent produce SMILES for a named compound (drug/coformer names are extracted reasonably — name_drug F1 ≈ 0.52, name_coformer ≈ 0.63) via chemical knowledge or a name→SMILES tool (PubChem / OPSIN / RDKit), then canonicalize — this is where canonicalization finally pays off, because tool/knowledge SMILES will be rendered differently from gold; and/or (b) feed structure-figure images/captions to the agent so it can read off the same structures the annotators used. Either way, keep 002's canonicalization step — it is the necessary partner to any SMILES-producing change, just not sufficient on its own. Separately, overall Macro-F1 being ~0.02 *under* the ChemX baseline is a property of the 001 base agent (weaker name_cocrystal / ratio / photostability), not of this change, and is the broader gap 003+ must close.
