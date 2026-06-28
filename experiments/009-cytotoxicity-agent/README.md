# Experiment 009 — cytotoxicity-agent

## Scope

Port the proven table-aware nanomaterial extraction recipe (006 seltox / 008 synergy) to the **cytotoxicity** domain — a new `extract.py` + `prompt.md` adapting the extractor to cytotoxicity's 21-field schema, with gold-dtype-derived format normalization. No new technique.

## Goal / hypothesis

Beat the single-agent baseline on cytotoxicity. Published Macro-F1 **0.182**; recomputed over our frozen 10-paper subset = **0.205** (the apples-to-apples number to beat) via `core.baseline.baseline_metrics`. Hypothesis: table-aware extraction + format normalization recovers fields the baseline scores low on, lifting Macro-F1 well above 0.205, mirroring the other nanomaterial wins.

## Domain(s)

cytotoxicity (ai-chem/Cytotox) — nanoparticle cytotoxicity against human/animal cell lines: material/shape/coating/synthesis, sizes & zeta, cell metadata, exposure time & concentration, assay + viability%.

## Base

`4af74a75e1b0c4c2cae5bcdac688ee0f1c44cd32`

## Result

Per-field F1 from `core.eval` over the frozen 10-paper subset (`core/subsets/cytotoxicity.json`), 1 run, `HARNESS_CONCURRENCY=10`, model `claude-sonnet-4-6`, `max_turns=1`. Baseline = ChemX single-agent predictions recomputed over the SAME subset via `core.baseline.baseline_metrics`. Full numbers in `results.csv`.

| Field                    | Baseline F1 | This experiment F1 | Δ          |
| ------------------------ | ----------- | ------------------ | ---------- |
| material                 | 0.359       | 0.409              | +0.050     |
| shape                    | 0.172       | 0.247              | +0.075     |
| coat_functional_group    | 0.078       | 0.395              | +0.317     |
| synthesis_method         | 0.140       | 0.169              | +0.028     |
| surface_charge           | 0.354       | 0.361              | +0.007     |
| core_nm                  | 0.000       | 0.098              | +0.098     |
| size_in_medium_nm        | 0.000       | 0.522              | +0.522     |
| hydrodynamic_nm          | 0.042       | 0.055              | +0.014     |
| potential_mv             | 0.266       | 0.522              | +0.256     |
| zeta_in_medium_mv        | 0.057       | 0.522              | +0.465     |
| no_of_cells_cells_well   | 0.072       | 0.390              | +0.318     |
| human_animal             | 0.613       | 0.495              | **-0.118** |
| cell_source              | 0.634       | 0.498              | **-0.137** |
| cell_tissue              | 0.317       | 0.477              | +0.160     |
| cell_morphology          | 0.196       | 0.428              | +0.232     |
| cell_age                 | 0.129       | 0.177              | +0.048     |
| time_hr                  | 0.326       | 0.522              | +0.196     |
| concentration            | 0.098       | 0.306              | +0.207     |
| test                     | 0.269       | 0.384              | +0.115     |
| test_indicator           | 0.177       | 0.319              | +0.142     |
| viability_%              | 0.000       | 0.000              | 0.000      |

**Macro-F1:** baseline `0.205` → this `0.347` (Δ `+0.143`, +70% relative)

This delta held even though **3 of the 10 papers contributed zero rows** to our run (see weak points below) — i.e. the win comes from the 7 papers that succeeded, and the ceiling is higher once the failures are fixed.

## Conclusion

**KEEP.** The hypothesis held decisively: the 006/008 table-aware single-call recipe + gold-dtype format normalization, ported to cytotoxicity, lifts Macro-F1 from the 0.205 subset baseline to **0.347** (Δ +0.143), far beyond any plausible noise band over a 0.205 baseline. The format-normalization lever (raw-float `str(float(x))` rendering; `time_hr` as an integer string; text/`NOT_DETECTED` for the 12 categoricals) recovered the numeric size/zeta/time/concentration/seeding fields the baseline scored near-0 on (e.g. `size_in_medium_nm` 0.000 → 0.522, `zeta_in_medium_mv` 0.057 → 0.522).

The decisive prompt finding: cytotoxicity gold is **figure-bound** — most subset papers have ZERO tables in the docling (no-OCR) markdown and the dose-response viability percentages live only in plots. `viability_%` is therefore 0.000 for BOTH us and the baseline, so it is not where the contest is won. What wins is producing **one row per tested (cell × dose × time) condition with correctly repeated metadata**, enumerated from the Methods/figure-captions dose-and-time series even when the viability number itself is unreadable (emit the row with `viability_% = NOT_DETECTED`). The first prompt version, which restricted rows to "conditions with a numeric viability," produced 0–1 rows/paper and scored 0.034 (worse than baseline); removing that restriction is the entire difference. This is still the SAME recipe (text-only, single call, format-norm) — no vision, no tools.

### Brutally-honest weak points

- **Two fields LOST to baseline:** `human_animal` (0.613 → 0.495) and `cell_source` (0.634 → 0.498). These are the baseline's strongest fields; our over-/under-production of rows per cell line shifts the multiset multiplicity away from gold. Calibrating rows-per-cell-line is the obvious follow-up lever.
- **3 of 10 papers scored 0 (lost entirely), suppressing our mean:**
  - `136_hanley2009.pdf` and `139_landgraf2015.pdf` — the agent **timed out at 900 s** (the `core/agent.py` subprocess timeout) on a single `max_turns=1` call, returning `[]`. The expanded "enumerate every dose×time row" prompt makes the model generate very large outputs, and on these papers it exceeds the wall clock.
  - `138_hoskins2012.pdf` (225 gold rows, the largest) — **JSON parse failure**: the model emitted reasoning prose ("Restarting the JSON cleanly. For MTS/CellTiterBlue…") instead of a bare array, so `extract()` fell back to `[]`. The huge enumeration target pushed it out of strict-JSON mode.
  - Net: the 0.347 is a **floor** — fixing the timeouts/JSON-robustness on these 3 papers can only raise it.
- **`viability_%` is a structural 0** for text-only extraction (data is in figures). Only multimodal/figure-digitization could move it — but the baseline is also 0 there, so it does not block beating the baseline.

### Infra issues flagged (NOT fixed — core is frozen)

1. **`core/subsets/cytotoxicity.json` is untracked on `main`.** Only `cocrystals/nanozymes/seltox/synergy` subset JSONs are committed (`git ls-files core/subsets/`); the cytotoxicity one exists only in `main`'s working tree, so a fresh worktree does NOT get it and `eval_subset` silently falls back to a wrong first-n slice (the first failed run scored against the wrong papers with a 0.234 baseline). I copied it into this worktree to run; the orchestrator should **commit `core/subsets/cytotoxicity.json` on `main`**.
2. **`core/cache/` is gitignored and per-worktree absent.** I symlinked the worktree's `core/cache` → `main`'s to reuse the cached PDFs/parses. A documented setup step (or a shared cache path) would prevent the initial "No cached PDF" failures.
3. **`core/agent.py` 900 s subprocess timeout** is too tight for large-enumeration cytotoxicity papers and silently turns a slow paper into `[]`. Consider a longer/ configurable timeout or chunked extraction for high-row papers. (Reported only; core not touched.)
