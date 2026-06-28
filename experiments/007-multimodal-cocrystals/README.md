# Experiment 007 — multimodal-cocrystals (cocrystals)

## Scope

Add **vision** to the cocrystals agent: render each PDF's pages to images (`core.papers.render_pages`) and let `claude -p` **Read** them (via `run_claude(allowed_tools=['Read'], add_dirs=[image_dir])`), so it can read **structure figures and plots the text loses**. Built on 003's recipe (text markdown + PubChem name→SMILES + RDKit canonicalization) — vision is **additive**: the agent reads SMILES off structure diagrams (where the cocrystals gold SMILES actually come from — `_origin = chart/figure/scheme`) and reads any figure/table-locked values, then the deterministic post-step canonicalizes and PubChem-fills remaining names. Verified at the mechanism level: `claude -p` Read sees the structures and reads SMILES off 2D diagrams.

## Goal / hypothesis

Beat 003's **0.478** (text-only name→SMILES) on the same 9-paper cocrystals subset — especially the SMILES fields (003: `SMILES_drug` 0.444, `SMILES_coformer` 0.625) by reading structures directly from figures rather than only resolving names. Three honest outcomes, all informative: vision wins (adopt it), ties (name→SMILES was already optimal), or adds noise (negative result). Also watch whether vision lifts the weak `name_cocrystal` (003: 0.485 vs 0.726 baseline) by reading figure/scheme labels. Run 3×, report mean ± spread vs 003 (0.478) and the ChemX subset baseline (0.345).

## Domain(s)

cocrystals (same 9-paper frozen subset, `core/subsets/cocrystals.json`).

## Base

`d755d43357cd9d72a83a8bd6b9f6117e7ce0e4e7`

## Result

<per-field F1 (ours vs 003 vs baseline) over the 9 papers; Macro-F1 mean ± spread over 3 runs vs 003 0.478 and baseline 0.345; SMILES fields before/after; vision cost overhead; reference `results.csv`>

## Conclusion

<did reading figures beat/complement name→SMILES? which fields moved? cost vs benefit? keep / discard / needs-followup>
