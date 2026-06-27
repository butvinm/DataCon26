# Experiments — global ledger

The lab notebook for this project. One row per experiment, newest at the top. Updated **only on `main`, after merging** an experiment branch — never edited inside a worktree. See `../CLAUDE.md` for the full workflow.

> Eval-change log: note here whenever `core/eval.py` or the frozen eval subset changes, since that invalidates the absolute numbers of earlier experiments.

## Summary

| #          | Slug | Domain(s) | Goal | Macro-F1 (base → exp) | Decision |
| ---------- | ---- | --------- | ---- | --------------------- | -------- |
| _none yet_ |      |           |      |                       |          |

## Conclusions & next actions

<Synthesis after each wave: what worked, what didn't, which techniques to combine, what to try next.>

## Backlog — hypotheses & open questions

Carried-forward ideas and known issues, queued so they steer experiment selection. Promote an item to a numbered experiment when we act on it.

- **Canonicalize SMILES inside `extract()`.** The bench scores gold SMILES as RDKit-canonical but predictions raw (`core/README.md` → "Known asymmetry"), which is why the baseline scores `SMILES* F1 = 0.0` on cocrystals / complexes / benzimidazole / oxazolidinone. Hypothesis: running RDKit canonicalization in the agent's output lifts those fields from 0.0 with little effort — likely the cheapest points available. Test on cocrystals first (`SMILES_drug`, `SMILES_coformer`).
- **Port + validate magnetic/seltox scoring.** These two are scored by ChemX over a fixed article list (in ChemX `constants.py` as `MAGNETIC_ARTICLES`/`SELTOX_ARTICLES`) with a fiddly pdf-key reconciliation (pred `1_2736303` vs list `1.2736303.pdf`). Needs porting + reproducing `metrics_{magnetic,seltox}_from_single_agent.csv` to ~1e-16 before either is comparable. Blocks targeting Nanomag (0.034, easiest-win bonus).

## Open question blocking experiment 001

- **Where do the source PDFs come from?** ChemX gives gold annotations + pdf _names_, not the PDF files. `core/harness.paper_loader` is the seam, but nothing fetches/parses papers yet. Resolve sourcing (HF? ChemX repo? fetch by DOI?) before scoping 001.
