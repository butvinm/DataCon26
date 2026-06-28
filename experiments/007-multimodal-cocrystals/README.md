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

Vision-augmented agent (003's recipe + the agent Reads 15–24 rendered page PNGs via `claude -p`'s Read tool), 3 runs over the same 9-paper subset.

**Headline Macro-F1, 3 runs:** `[0.3365, 0.3524, 0.3365]` → **mean 0.3418 ± 0.0075**. The bar (003 text-only) = **0.478**; ChemX subset baseline = 0.345. **Delta vs 003 = −0.136** (vision is much worse); delta vs baseline = −0.003 (vision drops us back to ~baseline).

Key fields, **vision vs 003 (text-only)** — every field dropped:

| Field | 007 vision | 003 text | Δ |
|---|--:|--:|--:|
| `SMILES_drug` | 0.222 | 0.444 | **−0.222** |
| `SMILES_coformer` | 0.519 | 0.625 | −0.106 |
| `name_cocrystal` | 0.393 | 0.485 | −0.092 |
| `name_drug` | 0.407 | ~0.52 | −0.11 |
| `name_coformer` | 0.296 | ~0.62 | −0.32 |
| `ratio_cocrystal` | 0.407 | ~0.52 | −0.11 |

**Cost:** $12.90 equiv-API for the 3 runs = **~$0.54/call (~3× the text-only ~$0.19)**, 165k output tokens.

## Conclusion

**Discard. The multimodal/vision path is worse for cocrystals — a clean, important negative result.** Two distinct failures:

1. **The model is a worse SMILES source than a name→database lookup.** Reading a 2D structure diagram off a figure, the agent mis-reads structures and emits SMILES that RDKit-canonicalizes to the *wrong* molecule → `SMILES_drug` 0.44 → 0.22. PubChem name→structure resolution (003) is deterministic and correct; vision structure-reading is error-prone. So even on the figure-*sourced* SMILES, name-resolution wins because the compounds *have names*.
2. **Vision distracted the whole extraction.** Juggling 15–24 page images across a long multi-turn Read loop, the agent extracted the *text* fields less cleanly too — `name_cocrystal`, `name_drug`, `name_coformer`, `ratio` all dropped. The focused text-only agent is simply better at the structured-extraction task.

So vision was actively harmful here, at ~3× the cost. **003 (text + name→PubChem) stays the cocrystals recipe; the shipped solution is unchanged.**

Nuance worth stating (not overgeneralizing): this falsifies vision *for cocrystals*, where every structure has a resolvable name. Vision could still help on data that exists **only** in a plot/figure with no textual/name alternative (e.g. a value readable only off a graph) — untested here. But "feed page images and let it read" is not a free win; it traded accuracy and cost for nothing on this domain. The multimodal infra (`core.papers.render_pages`, `run_claude(add_dirs, Read)`) is kept — it works and is reusable — just not adopted for cocrystals.
