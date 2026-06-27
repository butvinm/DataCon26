# Experiments — global ledger

The lab notebook for this project. One row per experiment, newest at the top. Updated **only on `main`, after merging** an experiment branch — never edited inside a worktree. See `../CLAUDE.md` for the full workflow.

> Eval-change log: note here whenever `core/eval.py` or the frozen eval subset changes, since that invalidates the absolute numbers of earlier experiments.

## Roadmap

Living strategic plan — the long-horizon arc toward the deliverables. Updated as experiments conclude. Rubric: 40 extraction quality / 20 web UI / 20 code+README / 20 presentation; bonuses +5 per extra domain (max 8), +10 for both directions (small molecules + nanomaterials).

- **Phase 0 — Bench (DONE).** ChemX-faithful scorer (`core/eval.py`, validated to ~1e-16), docling PDF→markdown parsing, cocrystals 9-paper frozen subset. Baseline-to-beat on that subset: **Macro-F1 0.345**.
- **Phase 1 — First agent on cocrystals (current).** 001: establish our own starting point with a single hermetic `claude -p` call + the structured-output contract. Then iterate to beat 0.345 — first lever is SMILES canonicalization (baseline scores `SMILES* = 0.0`), then table-aware prompting.
- **Phase 2 — Lock a winning cocrystals recipe.** Beat the baseline confidently (delta > noise) on the full sourceable cocrystals set; freeze the recipe.
- **Phase 3 — Generalize for bonus points.** Add at least one **nanomaterial** domain (earns the +10 both-directions bonus, plus +5/domain). Candidates: nanozymes (baseline 0.164) or nanomag (0.034, but needs the magnetic/seltox eval port first — see Backlog). Each new domain: source OA papers → freeze subset → port the agent.
- **Phase 4 — Web UI (20 pts).** Streamlit/Gradio: upload PDF → `core.papers` parse → `extract()` → table. Reuses the same agent behind the bench.
- **Phase 5 — Final metrics + packaging.** Scale subsets toward the full sourceable OA set per targeted domain for the reported numbers; polish README/repo; optional Claude Code plugin demo as a presentation wow-factor.

Cross-cutting discipline: keep the bench frozen, trust only deltas above run-to-run noise, expand subsets before final claims, and run the extraction `claude -p` hermetically (see `../CLAUDE.md`).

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

## Resolved

- **PDF sourcing** (was blocking 001): PDF _downloading is not part of the task_ — the system is given a PDF. We assemble the eval set as one-time data-prep: fetch OA PDFs by DOI (`scripts/fetch_pdfs.py`, Unpaywall) into `core/cache/pdfs/`, with manual download for publisher-blocked ones. Cocrystals: 9/13 sourced + parsed + frozen.
