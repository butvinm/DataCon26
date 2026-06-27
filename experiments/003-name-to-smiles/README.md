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

The change: identical to 001 (same prompt, same `claude-sonnet-4-6`, one hermetic `claude -p` per paper) plus ONE deterministic post-step in `extract()` — for every extracted `name_drug` / `name_coformer` that is present (not `NOT_DETECTED`), resolve it to SMILES via PubChem PUG-REST (`/property/IsomericSMILES/TXT`, with `CanonicalSMILES`/`SMILES`/`ConnectivitySMILES` fallbacks on HTTP 400), RDKit-canonicalize via `core.eval.canon_smiles`, and write it into `SMILES_drug` / `SMILES_coformer`. On any not-found / network / API failure the field stays `NOT_DETECTED` (never invented). Lookups cached in-process and persisted to `pubchem_cache.json` (21 distinct names cached).

**SMILES per-field F1, before vs after:**

| Field           | 001/002 (before) | 003 (after) |
| --------------- | ---------------- | ----------- |
| SMILES_drug     | 0.000            | **0.444**   |
| SMILES_coformer | 0.000            | **0.625** (3-run mean; 0.616 in run 1) |

Both SMILES fields moved decisively off 0.0.

**Full per-field F1 (representative run 1, written to `results.csv`) vs ChemX single-agent baseline:**

| Field                   | Ours F1 (run 1) | Baseline F1 |
| ----------------------- | --------------- | ----------- |
| name_cocrystal          | 0.485           | 0.726       |
| ratio_cocrystal         | 0.545           | 0.615       |
| name_drug               | 0.545           | 0.630       |
| **SMILES_drug**         | **0.444**       | **0.000**   |
| name_coformer           | 0.616           | 0.222       |
| **SMILES_coformer**     | **0.616**       | **0.111**   |
| photostability_change   | 0.098           | 0.111       |

**Headline Macro-F1, 3 runs** (nondeterministic agent; name→SMILES resolution itself deterministic given the names): `[0.4786, 0.4772, 0.4772]` → **mean 0.4777, std(pop) 0.0006, min 0.4772, max 0.4786**. Baseline (recomputed) = **0.3450**. Mean delta = **+0.1327** — well above the ±0.001 run-to-run band.

**Resolution hit-rate:** of the drug/coformer names the model extracted, PubChem resolved **100%** every run (38/38, 46/46, 46/46). Every name the agent emitted was a real, PubChem-known compound, so resolution never fell back to `NOT_DETECTED`.

## Conclusion

**Hypothesis confirmed. Keep.** Name→SMILES resolution moved both SMILES fields off 0.0 (drug 0.000→0.444, coformer 0.000→0.625) and lifted mean Macro-F1 from the 001/002 ~0.325 region to **0.4777 ± 0.0006**, beating the 0.345 baseline by **+0.1327** — comfortably outside the noise band and the first experiment to actually beat baseline. This validates 002's diagnosis: gold SMILES are figure-sourced so a text-only agent can never emit them, but the agent extracts compound *names* well and those names resolve deterministically to the same structures the annotators drew. The 100% PubChem hit-rate confirms resolution coverage is not the limiter.

What limits it now, in order:

1. **Molecule mismatch with figure-gold (the SMILES_drug gap).** SMILES_coformer F1 (0.616) exactly equals name_coformer F1 — every correctly-named coformer also SMILES-matched gold (coformers are common small acids/amides PubChem nails). But SMILES_drug F1 (0.444) is *below* name_drug F1 (0.545): some correctly-named drugs resolve to a PubChem structure that doesn't match the figure-derived gold (stereochemistry, salt/neutral form, or tautomer differences). So even perfect resolution can't fully match figure-gold for the harder drug molecules.
2. **Name-extraction errors** cap both the name and SMILES fields (SMILES F1 ≤ name F1 by construction, since a wrong name resolves to a wrong-but-real molecule scored as fp/fn). Lifting name_drug/name_coformer/name_cocrystal lifts SMILES for free.
3. **Base-agent weakness unrelated to this change:** photostability_change (0.098) and name_cocrystal (0.485, *below* the 0.726 baseline) are the biggest remaining drags and are properties of the 001 base prompt, not of resolution.

**What 004 should try:** attack the base agent's weak fields now that SMILES is solved — especially photostability_change (worst field, 0.10) and name_cocrystal (we lose 0.24 F1 to baseline here). Separately, probe the SMILES_drug-vs-name_drug gap: inspect which named drugs mismatch figure-gold (likely stereochemistry/salt-form), and consider stripping stereo / using a parent-compound lookup to align with how annotators encoded the gold. Resolution itself is a solved, free, deterministic lever — carry it forward into every future cocrystals experiment.
