# Experiments — global ledger

The lab notebook for this project. One row per experiment, newest at the top. Updated **only on `main`, after merging** an experiment branch — never edited inside a worktree. See `../CLAUDE.md` for the full workflow.

> Eval-change log: note here whenever `core/eval.py` or the frozen eval subset changes, since that invalidates the absolute numbers of earlier experiments.
>
> - **2026-06-28 (bench extension, `d8f681b`):** vendored single-agent baselines for the 5 remaining domains (synergy, cytotoxicity, oxazolidinone, benzimidazole, complexes) from ChemX `LLM/result/from_single_agent/<ds>/pred.csv`. cytotoxicity/oxazolidinone/benzimidazole reproduce the published per-field metrics to ~1e-16 (STRICT); synergy/complexes are APPROX (vendored pred doesn't perfectly reproduce ChemX's headline aggregate — synergy off only on the stray-space ZOI_drug column, complexes pred covers 3/4 articles). Frozen subsets added for synergy(13)/cytotoxicity(10)/magnetic(10)/benzimidazole(6)/oxazolidinone(2). `validate_eval` now covers all 9 domains.
> - **2026-06-28 (infra, `1ed9ef1`):** `core/agent.py` now sets `CLAUDE_CODE_MAX_OUTPUT_TOKENS=32000` to stop JSON truncation on verbose many-field domains (the model's truncation-continuation came back as non-JSON → whole paper lost to `[]`, and the spiral ran to the 900s timeout). Shared infra, not the frozen ruler. Experiment 008 predates this fix, so its score slightly underestimates.

## Roadmap

Living strategic plan — the long-horizon arc toward the deliverables. Updated as experiments conclude. Rubric: 40 extraction quality / 20 web UI / 20 code+README / 20 presentation; bonuses +5 per extra domain (max 8), +10 for both directions (small molecules + nanomaterials).

- **Phase 0 — Bench (DONE).** ChemX-faithful scorer (`core/eval.py`, validated to ~1e-16), docling PDF→markdown parsing, cocrystals 9-paper frozen subset. Baseline-to-beat on that subset: **Macro-F1 0.345**.
- **Phase 1 — First agent on cocrystals (DONE).** 001 proved the hermetic `claude -p` structured-output path (parity, 0.324). 002 falsified naive SMILES canonicalization but diagnosed the figure-sourced-SMILES problem.
- **Phase 2 — Winning cocrystals recipe (DONE, 003).** 001 base + PubChem name→SMILES resolution + RDKit canonicalization → **0.478 ± 0.001 vs 0.345 baseline (+0.133)**, beaten decisively over 3 runs on the 9-paper subset. Recipe frozen; carry resolution forward. (Optional 004 polish: photostability_change, name_cocrystal — low marginal value, we already win.)
- **Phase 4 — Web UI + README (DONE).** `solution/` (003 recipe promoted to product code) + `app/streamlit_app.py` (upload PDF → docling parse → `extract()` → table + CSV; verified serving). Concise Russian solution README; task spec preserved in `docs/TASK.md`. **→ The project is now in a submittable state** (extraction beats baseline + working UI + reproducible repo).
- **Phase 3 — Generalize for bonus points (DONE; 004 nanozymes, 006 seltox, 008 synergy).** Nanozymes **0.560 vs 0.254 (+0.306)**, seltox **0.516 vs 0.179 (+0.337)**, synergy **0.383 vs 0.076 (+0.306)** — all nanomaterials, all via the same table-aware recipe (no new technique). **Four won domains across both directions ⇒ +10 both-directions bonus + bonus/domain (capped at +8 domains).**
- **Phase 3b — Full-sweep the remaining domains (IN PROGRESS).** Bench extended (`d8f681b`): vendored single-agent baselines + frozen subsets for the 5 remaining domains. Order (sequential, small subsets, conc 10, 1 round, truncation-fixed): synergy ✅(008) → **cytotoxicity** (base 0.205, 10 papers, next) → magnetic (base 0.033, 10) → benzimidazole (base 0.270, 6) → oxazolidinone (base 0.491, 2 — high bar, likely a loss). **complexes is not feasible via auto-fetch** (3 of 4 OA PDFs are Elsevier/ACS publisher-blocked; needs manual PDFs).
- **Phase 5 — Final metrics + presentation polish (optional).** Scale subsets toward full sourceable OA sets for stronger headline numbers; results figure; optional Claude Code plugin demo as a presentation wow-factor.

Cross-cutting discipline: keep the bench frozen, trust only deltas above run-to-run noise, expand subsets before final claims, and run the extraction `claude -p` hermetically (see `../CLAUDE.md`).

## Summary

| #   | Slug                  | Domain(s)  | Goal                                           | Macro-F1 (base → exp)                    | Decision |
| --- | --------------------- | ---------- | ---------------------------------------------- | ---------------------------------------- | -------- |
| 001 | baseline-agent        | cocrystals | Establish our starting point; prove JSON path  | 0.345 → 0.324 (−0.021)                   | keep     |
| 002 | smiles-canon          | cocrystals | Canonicalize predicted SMILES to beat baseline | 0.345 → 0.325 ± 0.001 (−0.020)           | discard  |
| 003 | name-to-smiles        | cocrystals | Resolve extracted names → SMILES (PubChem)     | 0.345 → **0.478 ± 0.001 (+0.133)**       | **keep** |
| 004 | nanozymes-agent       | nanozymes  | Port a table-aware agent to the nano track     | 0.254 → **0.560 ± 0.035 (+0.306)**       | **keep** |
| 005 | standardize-output    | nanozymes  | Representation-standardization post-step       | +0.0097 over 004 (deterministic, paired) | **keep** |
| 006 | seltox-agent          | seltox     | Port the table-aware agent to a 3rd domain     | 0.179 → **0.516 ± 0.029 (+0.337)**       | **keep** |
| 007 | multimodal-cocrystals | cocrystals | Add vision (Read page images) over 003         | 0.478 → 0.342 ± 0.008 (−0.136)           | discard  |
| 008 | synergy-agent         | synergy    | Port table-aware recipe to a 4th domain        | 0.076 → **0.383 (+0.306)**               | **keep** |

> **Milestone (008): fourth won domain.** Synergy (silver-NP + antibiotic antibacterial synergy, nanomaterials) Macro-F1 **0.383 vs 0.076** over its 13-paper subset (+0.306; **every one of 29 fields beats baseline**, 13 baseline-zero fields recovered to ~0.4–0.48). Same table-aware recipe, no new technique → continued strong generalization. Single representative run (noise band skipped for speed; delta ~10× the seltox band). _(Run predates the `1ed9ef1` truncation fix, so it slightly underestimates — at least one verbose paper truncated to `[]`.)_ **Four won domains across both directions.**
>
> **Milestone (006): third won domain.** Seltox (silver-NP antimicrobial, nanomaterials) Macro-F1 **0.516 ± 0.029 vs 0.179** over its 11-paper subset (+0.337; every field beats baseline, worst run 0.495). The nanozymes table-aware recipe transferred with **no new technique** → strong generalization evidence. Surfaced + fixed two infra wins now in `core`: the 300→900s timeout (large papers) and 4× concurrent harness. **Three won domains; +5 more bonus.**
>
> **Milestone (003): cocrystals baseline beaten.** Macro-F1 0.478 vs 0.345 over the 9-paper subset (+0.133, ~38% relative, far outside the ±0.001 noise band). Recipe = 001 base agent + deterministic PubChem name→SMILES resolution + RDKit canonicalization. Carry the resolution step forward into all future cocrystals experiments.
>
> **Milestone (004): both directions covered.** Nanozymes (nanomaterials track) Macro-F1 **0.560 ± 0.035 vs 0.254** over the 19-paper subset (+0.306; worst of 3 runs 0.516 still beats baseline). Two won domains across both ChemX directions → unlocks the **+10 both-directions bonus + 5/domain**. Win driven by table-aware extraction recovering fields the baseline missed entirely (temperature/depth 0→~0.7, surface, syngony, catalyst-conc fields). _(Number re-measured after the `core/agent.py` NUL-byte fix; the original run scored 0.408 because 6/19 papers crashed on embedded NULs and were counted as all-misses.)_

## Conclusions & next actions

**After 001 (cocrystals baseline):** Our stack reaches parity with ChemX's single-agent on cocrystals — Macro-F1 0.324 vs 0.345 over the 9 frozen papers, a statistical tie on a single nondeterministic run. The hermetic single-call path (`core.agent.run_claude`, `claude-sonnet-4-6`, `max_turns=1`) is **proven**: 9/9 papers returned valid fence-free JSON, zero parse failures. We already beat baseline on `name_coformer` (0.630 vs 0.222).

Three gaps, in priority order:

1. **SMILES canonicalization (→ 002, highest leverage).** `SMILES_drug`/`SMILES_coformer` score ~0 for us and the baseline because `core.eval` canonicalizes gold SMILES but matches predictions raw. RDKit-canonicalizing predicted SMILES inside `extract()` is the clean, principled fix — and these fields are currently free points.
2. **`photostability_change` floored at 0.111 (lower priority, overfitting risk).** Gold mixes surface forms (`increases`/`decrease`/`does not change`); our singular-only contract misses correct-meaning predictions. Mapping outputs to the gold's exact strings could win the field but edges toward fitting the annotation convention — handle carefully, not first.
3. **Under/over-extraction (prompt tightening).** 3 papers returned `[]` despite gold rows (dhakar2019 is nanosponges, arguably not classic cocrystals); diniz2024 over-extracted (10 vs 5). A recall/precision follow-up.

Also worth doing soon: confirm the run-to-run noise band (a few repeats of 001) so future deltas are judged against real noise, not a guess.

**After 002 (SMILES canonicalization — discarded, but a key diagnosis):** Canonicalization was a measurable **no-op** (Macro-F1 0.325 ± 0.001, still ~0.02 _below_ baseline). Root cause, diagnosed concretely: the model emits `NOT_DETECTED` for **every** SMILES, so there is nothing to canonicalize. Why — a **sourcing mismatch**: every gold SMILES has `_origin ∈ {chart, figure, scheme}` (annotators derived structures from figures), but our prompt forbids deriving SMILES from figures and the papers print no SMILES as text. A compliant text-only agent literally cannot produce them. The noise band is now measured: **±0.001** over 3 runs — tiny, so real deltas are easy to detect.

This redirects the SMILES lever:

1. **→ 003: name→SMILES resolution (highest leverage).** Drug/coformer _names_ extract well (name_drug 0.52, name_coformer 0.63). Resolve those names to SMILES via a tool (PubChem / OPSIN), then canonicalize (002's step finally pays off, since tool SMILES render differently from the figure-derived gold). The math: lighting up both SMILES fields to ~0.4 lifts Macro-F1 to ~0.43 — decisively past 0.345.
2. **Close the base-agent gap (later).** Independently of SMILES, we trail baseline on `name_cocrystal` / `ratio_cocrystal` / `photostability_change` — a prompt-quality experiment for 004+.

**After 003 (name→SMILES — KEEP, baseline beaten +0.133):** Confirmed. `SMILES_drug` 0→0.444, `SMILES_coformer` 0→0.625; Macro-F1 **0.478 ± 0.001 vs 0.345**. 100% PubChem resolution hit-rate, so coverage isn't the limiter. Cocrystals is now a **won domain**. Remaining cocrystals limiters (all secondary now): (1) `SMILES_drug` (0.444) lags `name_drug` (0.545) — some correctly-named drugs resolve to a structure that mismatches figure-gold (stereochem / salt / tautomer); (2) name-extraction errors cap both name and SMILES; (3) base-agent weak fields `photostability_change` (0.10) and `name_cocrystal` (0.485 vs 0.726 baseline).

**Strategic inflection — the big point opportunities are no longer more cocrystals tuning** (we already beat baseline decisively). Highest-value next moves: **(A)** a nanomaterial domain for the +10 both-directions bonus and +5/domain; **(B)** the web UI (20 rubric pts, untouched); **(C)** marginal cocrystals polish (004: photostability/name_cocrystal). Recommend A or B over C.

**After 004 (nanozymes — KEEP, baseline beaten +0.154):** Both A and B are now done — web UI shipped (Phase 4) and nanozymes won. Macro-F1 **0.408 ± 0.035 vs 0.254** over 19 papers; a plain table-aware single-call agent (no name→SMILES) recovered fields the baseline scored 0 on (depth, temperature) and the catalyst-condition fields. Higher variance (±0.035) than cocrystals — many numeric/unit fields are extraction-sensitive — but the win is safe (worst run 0.375 > 0.254). Two won domains, both directions, web UI, README ⇒ **all required deliverables + the both-directions bonus secured.** Remaining is pure upside: more +5 domains (need the nanomag/seltox eval port), scaling subsets toward full OA sets for stronger headline numbers, and presentation polish. Minor known bug: NUL bytes in some nanozyme paper markdown crash that paper's `claude -p` call (caught by harness → counted as misses); stripping NULs before the call would lift 004 slightly.

**After NUL fix + 005:** The NUL bug was fixed in `core/agent.py` (strip `\x00` before the call) and nanozymes **re-measured to 0.560 ± 0.035** (6/19 papers were crashing → all-misses; original 0.408 was a NUL artifact). Experiment **005** then added a representation-standardization post-step on the nanozymes agent: a single, provably-safe rule (micro-sign `µ`/U+00B5 → `μ`/U+03BC, the model's own inconsistent glyph → gold's consistent one) for a **deterministic +0.0097 macro-F1** (paired design cancels agent noise). Notably, 005 _rejected_ four other "fixes" (dash unification, spacing, case-folding, scaling factors) because gold is internally inconsistent on them — chasing them would fit the answer key, not standardize. A textbook honest result: small, isolated, generalizable, no overfitting — good material for the presentation's "rigor" story.

**After 006 (seltox) + 007 (multimodal):** Seltox is a 3rd won domain (**0.516 vs 0.179, +0.337**) via the same table-aware recipe — no new technique → strong generalization. Two infra wins surfaced and now in `core`: the 300→900s `claude -p` timeout (large papers were timing out) and a **4-worker concurrent harness** (`HARNESS_CONCURRENCY`, ~4× faster) — enabled by the large usage quota. Added **usage instrumentation** (`core/agent.py` accumulator + `scripts/measure_cost.py`): extraction is **~$0.19 and ~10 s per paper** (equiv pay-per-token; flat-subscription actual). **007 tested the multimodal/vision path** (render pages → agent Reads images, infra in `core.papers.render_pages` + `run_claude(add_dirs, Read)`, mechanism verified — it really sees structure figures): **discarded — vision is WORSE for cocrystals** (0.342 vs 003's 0.478, ~3× cost). The model mis-reads 2D structures (worse SMILES source than a deterministic PubChem name lookup, 0.22 vs 0.44) and juggling 15–24 page images distracted the text extraction (every field dropped). Honest, important negative result; vision could still help where data lives _only_ in a figure with no name/text alternative (untested). Shipped solution unchanged (003 stays).

## Backlog — hypotheses & open questions

Carried-forward ideas and known issues, queued so they steer experiment selection. Promote an item to a numbered experiment when we act on it.

- **Canonicalize SMILES inside `extract()`** — _tried in 002, insufficient alone._ On cocrystals the model emits no SMILES to canonicalize (gold is figure-sourced; prompt forbids deriving from figures). Canonicalization is kept as the necessary partner to any SMILES-producing change, but is a no-op on its own here. May still matter on domains where papers print SMILES as text (oxazolidinone/benzimidazole) — re-test there.
- **Name→SMILES resolution (→ 003).** Resolve extracted `name_drug`/`name_coformer` to SMILES via a tool (PubChem name lookup / OPSIN for IUPAC), then canonicalize. The principled way to move `SMILES_*` off 0.0 when structures live in figures. Watch for: ambiguous/trade names, tool network access, and over-resolving (don't invent a SMILES for a name the paper didn't give).
- **Port + validate magnetic/seltox scoring** — _done (honest/approximate)._ Vendored gold + baselines; verbatim ChemX fixed-article lists (58/65). ChemX's real eval `.npy` lists aren't public (appear ~2 entries longer), so we reproduce 0.034/0.045 only approximately and deliberately do not fabricate the missing IDs; `validate_eval` keeps cocrystals+nanozymes as the strict 1e-16 proof and treats magnetic/seltox as informational. Magnetic/seltox experiments can now run on our own sourced subsets like other domains.
- **Micro-sign canonicalization is a free, general unit-field win (from 005).** `µ`(U+00B5)→`μ`(U+03BC) is the model's-glyph→gold's-glyph normalization; gold consistently uses U+03BC. Worth carrying into any unit-heavy domain (seltox/synergy/cytotox have µ units). Monotonic-safe. Other representation rules (dashes/spacing/case) are NOT safe — gold is inconsistent on them.

## Resolved

- **PDF sourcing** (was blocking 001): PDF _downloading is not part of the task_ — the system is given a PDF. We assemble the eval set as one-time data-prep: fetch OA PDFs by DOI (`scripts/fetch_pdfs.py`, Unpaywall) into `core/cache/pdfs/`, with manual download for publisher-blocked ones. Cocrystals: 9/13 sourced + parsed + frozen.
