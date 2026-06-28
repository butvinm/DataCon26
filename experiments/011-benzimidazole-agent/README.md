# Experiment 011 — benzimidazole-agent

## Scope

Port the table-aware extraction recipe to the **benzimidazole** small-molecule domain — a new `extract.py` + `prompt.md` for benzimidazole's 7-field MIC schema, combining table-aware extraction of the antibacterial target fields with RDKit SMILES canonicalization (the cocrystals 002/003 lever) for the `smiles` field.

## Goal / hypothesis

Beat the single-agent baseline on benzimidazole. Published Macro-F1 **0.217**; recomputed over our frozen 6-paper subset = **0.270** (the number to beat) via `core.baseline.baseline_metrics`. Hypothesis: reading the MIC/activity tables cell-by-cell (compound × bacterium) plus RDKit-canonicalizing any text-printed SMILES lifts Macro-F1 above 0.270. Unlike the nanomaterial domains this is a small-molecule set with a scored `smiles` field (gold is RDKit-canonicalized, predictions scored raw — so canonicalizing our SMILES is the free-points lever cocrystals proved).

## Domain(s)

benzimidazole (ai-chem/Benzimidazoles) — benzimidazole derivatives tested for antibacterial activity: compound_id, smiles, target_type/relation/value/units (MIC etc.), bacteria.

## Base

`944123c8e2ba6559f054c3868513199882a1de7d`

## Result

Single representative run over the frozen 6-paper subset (`results.csv`), `HARNESS_CONCURRENCY=10`, sonnet-4-6, max_turns=1. Baseline recomputed over the same subset via `core.baseline.baseline_metrics` (subset 0.270; published full-set 0.217).

| Field | Baseline F1 | This exp F1 | Δ |
| --- | --- | --- | --- |
| compound_id | 0.438 | 0.403 | −0.035 |
| smiles | 0.000 | 0.000 | 0.000 |
| target_type | 0.466 | 0.476 | +0.010 |
| target_relation | 0.461 | 0.449 | −0.012 |
| target_value | 0.418 | 0.376 | −0.042 |
| target_units | 0.103 | 0.476 | +0.373 |
| bacteria | 0.004 | 0.135 | +0.131 |

**Macro-F1:** baseline `0.270` → this `0.331` (Δ `+0.061`)

## Conclusion

**KEEP — modest win, honest caveats.** Macro-F1 0.331 vs 0.270 (+0.061, ~2× the typical ±0.03 small-subset noise). The win is carried almost entirely by two fields: `target_units` (0.103→0.476, the µg/mL micro-sign + format normalization) and `bacteria` (0.004→0.135). Several fields drifted slightly negative (`compound_id`, `target_value`, `target_relation`) from row-multiplicity/precision differences vs gold — a calibration follow-up.

**Key negative finding — `smiles` is a structural 0.0 for both us and baseline, and the SMILES-canonicalization lever (002/003) does NOT transfer here.** Benzimidazole papers label compounds as series codes ("4a", "5c", …) with the actual structures in figures/schemes — they print no text SMILES to canonicalize, and the codes are not resolvable names (so PubChem name→SMILES, which won cocrystals, has nothing to resolve). A compliant text-only agent cannot produce these; moving `smiles` off 0.0 would need figure structure-recognition (007 multimodal was net-negative on cocrystals) or an SI/structure-parsing step — out of scope. The win stands without it because the baseline is also 0.0 there. Decision: keep as a baseline-beater; `smiles` and the slightly-regressed numeric fields are the documented ceiling.
