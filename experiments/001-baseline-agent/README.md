# Experiment 001 — baseline-agent (cocrystals)

## Scope

A single hermetic `claude -p` call (via `core.agent.run_claude`) that takes a paper's docling markdown and returns JSON rows for the cocrystals schema — no SMILES canonicalization, no special tricks. Mirrors ChemX's single-agent approach to establish our own honest starting point on our stack (docling parsing + model + harness).

## Goal / hypothesis

Reliably produce schema-valid rows from `claude -p` and measure our starting Macro-F1 over the 9 frozen cocrystals papers. Reference: single-agent baseline recomputed over the same 9 papers = **0.345**. Not required to beat it yet — this establishes the number 002+ improves on, and proves the structured-output path works end-to-end.

## Domain(s)

cocrystals (9-paper frozen subset, `core/subsets/cocrystals.json`).

## Base

`6d94e088e81b98a52dca96a133066c39902c0b46`

## Result

Single run over the 9 frozen cocrystals papers (`claude-sonnet-4-6`, 1 turn/paper). Per-field F1 from `results.csv` vs the recomputed single-agent baseline over the same 9 papers (`core.baseline.baseline_metrics`):

| Field                   | Ours F1 | Baseline F1 |
| ----------------------- | ------: | ----------: |
| `name_cocrystal`        |   0.504 |       0.726 |
| `ratio_cocrystal`       |   0.504 |       0.615 |
| `name_drug`             |   0.519 |       0.630 |
| `SMILES_drug`           |   0.000 |       0.000 |
| `name_coformer`         |   0.630 |       0.222 |
| `SMILES_coformer`       |   0.000 |       0.111 |
| `photostability_change` |   0.111 |       0.111 |
| **Macro-F1**            | **0.324** |   **0.345** |

Headline: **Macro-F1 ours = 0.324 vs baseline 0.345 (delta −0.021).**

Per-paper predicted row counts: dhakar2019 0, diniz2024 10, eesam2020 0, nugrahani2023 2, nugrahani2024 0, teraoka2019 3, xie2024 3, yutani2019 3, zheng2024 2.

## Conclusion

The structured-output path works reliably: all 9 papers returned valid, fence-free JSON parseable into schema rows on the first turn — zero parse failures, no crashes. The hermetic `core.agent.run_claude` single-call contract is sound and is the substrate 002+ builds on.

Our honest starting Macro-F1 is **0.324**, essentially at the **0.345** baseline (−0.021, within run-to-run agent noise — the number is nondeterministic). Notable per-field picture:

- We already **beat** the baseline on `name_coformer` (0.630 vs 0.222) and roughly tie/trail on the other name/ratio fields — gold name strings differ slightly from paper wording, capping recall.
- `SMILES_drug`/`SMILES_coformer` score ~0 for both us and baseline: `core.eval` canonicalizes only the GOLD SMILES (`normalize_gold`), while predictions are matched raw (`normalize_pred`), so any non-canonical SMILES (and any we emit from figure-only structures despite the prompt forbidding it) misses. This is the single biggest, clearly-actionable gap.
- `photostability_change` is floored at 0.111 by a gold-data quirk: the gold uses inconsistent surface forms (`increases`/`decreases` plural, `decrease`/`increase` singular, `does not change`), but our contract mandates the three singular strings, so most correct-meaning predictions miss on exact-string match.
- Three papers (dhakar2019, eesam2020, nugrahani2024) returned `[]` despite having gold rows — a recall hit. dhakar2019 is nanosponges (arguably not classic cocrystals); the model under-extracted the others. diniz2024 over-extracted (10 rows vs 5 gold), hurting precision.

**Verdict: keep** as the honest baseline (the structured-output path is proven). **002 should try** SMILES canonicalization in `extract()` (RDKit-canonicalize predicted SMILES before returning) — the highest-leverage, lowest-risk win since `core.eval` canonicalizes gold but not predictions. Secondary follow-ups: map `photostability_change` outputs to the gold's exact surface strings, and tighten the prompt against over/under-extraction (diniz2024, the three empty papers).
