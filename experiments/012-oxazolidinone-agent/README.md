# Experiment 012 — oxazolidinone-agent

## Scope

Port the benzimidazole (011) small-molecule MIC extractor to the **oxazolidinone** domain (identical 7-field schema) — a new `extract.py` + `prompt.md` with gold-dtype format normalization + RDKit SMILES canonicalization. No new technique.

## Goal / hypothesis

Beat the single-agent baseline on oxazolidinone. Published Macro-F1 **0.491** (the HIGHEST baseline of any domain); recomputed over our frozen 2-paper subset = 0.491 via `core.baseline.baseline_metrics`. Hypothesis is weak by design: this is the hardest baseline to beat (already strong) on only 2 sourceable OA papers, so a loss is plausible. We run it for completeness/honesty — measure whether the table-aware + format-norm recipe at least matches, and document where the strong baseline already wins.

## Domain(s)

oxazolidinone (ai-chem/Oxazolidinones) — oxazolidinone antibiotics: compound_id, smiles, target_type/relation/value/units (MIC), bacteria. Same schema as benzimidazole. Only 2 OA papers are sourceable.

## Base

`a0762d32e3f966dbc6be89057fe6e66fda3f4b88`

## Result

Per-field F1 from `core.eval` over the frozen 2-paper subset (`molecules27031103`, `ph16040516`), single run (N=1). See `results.csv`.

| Field             | Baseline F1 | This experiment F1 | Δ          |
| ----------------- | ----------- | ------------------ | ---------- |
| compound_id       | 0.805       | 0.951              | +0.146     |
| smiles            | 0.000       | 0.000              | 0.000      |
| target_type       | 0.777       | 0.951              | +0.174     |
| target_relation   | 0.805       | 0.951              | +0.146     |
| target_value      | 0.264       | 0.951              | +0.687     |
| target_units      | 0.000       | 0.951              | +0.951     |
| bacteria          | 0.782       | 0.951              | +0.169     |

**Macro-F1:** baseline `0.491` → this `0.815` (Δ `+0.325`)

## Conclusion

Hypothesis HELD, decisively and against expectation. The "weak by design" hypothesis (the strongest baseline, hardest to beat) was wrong: the 011 table-aware single-call recipe + gold-dtype format normalization beat the recomputed subset baseline 0.491 by +0.325 (0.815). Decision: **keep**.

Field diagnosis (honest):

- **The win is dominated by format normalization, not by the model reading the tables better.** Six of seven fields land at the SAME 0.951 F1 (precision 0.907, recall 1.000) — they all move as one block because once a record's `target_value` matches, the agent's `=`-default relation, `MIC` type, verbatim `compound_id`/`bacteria`, and normalized units all match too. The single residual loss (precision 0.907, fp 13/120.5) is a handful of over-extracted rows.
- **`target_units` is the largest single gain (+0.951): a pure encoding fix.** The oxazolidinone gold writes its units `μg/mL` with GREEK SMALL LETTER MU (U+03BC), verified by codepoint inspection — the OPPOSITE of the benzimidazole gold (MICRO SIGN U+00B5). The baseline scores **0.000** on units, almost certainly because it emitted the micro-sign (or `µg mL-1`) form that never matches the gold's Greek-mu codepoint. Our extractor standardizes MICRO SIGN → GREEK MU on predictions, so every unit matches. This is a measurement-encoding artifact, not chemistry — but it is exactly the kind of normalization the contract rewards, and it is real signal the baseline left on the table.
- **`target_value` (+0.687): baseline 0.264 → 0.951.** The baseline mangles the numeric formatting (likely float `.0`/trailing-zero drift); our verbatim comma→period passthrough mirrors `convert_comma` exactly, so `125`, `1.17`, `18.75` match as written.
- **`smiles` is 0.000 for BOTH and is unwinnable on these 2 papers.** The gold carries a real SMILES on every row, but the papers depict their oxazolidinone compounds only as drawn structures and print no machine-readable SMILES; the prompt forbids inventing one, so the agent emits `NOT_DETECTED` and every row is fp/fn. The baseline fails identically. Recovering `smiles` here would require name/structure→SMILES resolution (drawing OCR or IUPAC-name lookup), out of scope for a text-only extractor — flag for a future followup, not a regression.

Caveat on robustness: only 2 OA papers and N=1, so the absolute 0.815 has unquantified run-to-run variance. But the delta (+0.325) is far larger than any plausible single-run jitter and is driven by deterministic post-processing (units codepoint + numeric verbatim) rather than model luck, so the win is trustworthy in direction and rough magnitude.
