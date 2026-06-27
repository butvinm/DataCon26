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

| #   | Slug           | Domain(s)  | Goal                                          | Macro-F1 (base → exp)  | Decision |
| --- | -------------- | ---------- | --------------------------------------------- | ---------------------- | -------- |
| 001 | baseline-agent | cocrystals | Establish our starting point; prove JSON path | 0.345 → 0.324 (−0.021) | keep     |

## Conclusions & next actions

**After 001 (cocrystals baseline):** Our stack reaches parity with ChemX's single-agent on cocrystals — Macro-F1 0.324 vs 0.345 over the 9 frozen papers, a statistical tie on a single nondeterministic run. The hermetic single-call path (`core.agent.run_claude`, `claude-sonnet-4-6`, `max_turns=1`) is **proven**: 9/9 papers returned valid fence-free JSON, zero parse failures. We already beat baseline on `name_coformer` (0.630 vs 0.222).

Three gaps, in priority order:

1. **SMILES canonicalization (→ 002, highest leverage).** `SMILES_drug`/`SMILES_coformer` score ~0 for us and the baseline because `core.eval` canonicalizes gold SMILES but matches predictions raw. RDKit-canonicalizing predicted SMILES inside `extract()` is the clean, principled fix — and these fields are currently free points.
2. **`photostability_change` floored at 0.111 (lower priority, overfitting risk).** Gold mixes surface forms (`increases`/`decrease`/`does not change`); our singular-only contract misses correct-meaning predictions. Mapping outputs to the gold's exact strings could win the field but edges toward fitting the annotation convention — handle carefully, not first.
3. **Under/over-extraction (prompt tightening).** 3 papers returned `[]` despite gold rows (dhakar2019 is nanosponges, arguably not classic cocrystals); diniz2024 over-extracted (10 vs 5). A recall/precision follow-up.

Also worth doing soon: confirm the run-to-run noise band (a few repeats of 001) so future deltas are judged against real noise, not a guess.

## Backlog — hypotheses & open questions

Carried-forward ideas and known issues, queued so they steer experiment selection. Promote an item to a numbered experiment when we act on it.

- **Canonicalize SMILES inside `extract()`.** The bench scores gold SMILES as RDKit-canonical but predictions raw (`core/README.md` → "Known asymmetry"), which is why the baseline scores `SMILES* F1 = 0.0` on cocrystals / complexes / benzimidazole / oxazolidinone. Hypothesis: running RDKit canonicalization in the agent's output lifts those fields from 0.0 with little effort — likely the cheapest points available. Test on cocrystals first (`SMILES_drug`, `SMILES_coformer`).
- **Port + validate magnetic/seltox scoring.** These two are scored by ChemX over a fixed article list (in ChemX `constants.py` as `MAGNETIC_ARTICLES`/`SELTOX_ARTICLES`) with a fiddly pdf-key reconciliation (pred `1_2736303` vs list `1.2736303.pdf`). Needs porting + reproducing `metrics_{magnetic,seltox}_from_single_agent.csv` to ~1e-16 before either is comparable. Blocks targeting Nanomag (0.034, easiest-win bonus).

## Resolved

- **PDF sourcing** (was blocking 001): PDF _downloading is not part of the task_ — the system is given a PDF. We assemble the eval set as one-time data-prep: fetch OA PDFs by DOI (`scripts/fetch_pdfs.py`, Unpaywall) into `core/cache/pdfs/`, with manual download for publisher-blocked ones. Cocrystals: 9/13 sourced + parsed + frozen.
