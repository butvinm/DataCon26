# Experiment 005 — standardize-output (nanozymes)

## Scope

Take 004's nanozymes agent and add a deterministic **representation-standardization** post-step in `extract()`: normalize predicted **unit** strings (Unicode micro-sign `µ`/`μ`/`u`, case, whitespace) toward ChemX's gold convention, and canonicalize **numeric** formats (trailing zeros, decimal separator, simple scientific notation) — to recover exact-string matches that fail only on *representation*, not meaning. **Explicitly no categorical meaning-mapping / no guessing gold wordings** (that would overfit the answer key). Inspired by the DataCon День-4 lecture on data standardization.

## Goal / hypothesis

Lift the weak unit/numeric fields (`vmax_value`, `vmax_unit`, `km_unit`, `c_const_unit`, `ccat_unit`, `c_max`) and overall Macro-F1 above the current 004 result (**0.560 ± 0.035**) over the 19-paper subset (baseline 0.2538) — by recovering matches lost purely to representation differences. **Diagnostic-first:** inspect actual prediction-vs-gold mismatches to classify representation-diff (fixable) vs genuine extraction error (not fixable), and implement only normalizations justified by that inspection.

## Domain(s)

nanozymes (19-paper frozen subset, `core/subsets/nanozymes.json`).

## Base

`c6590fd7652b00675db3e7f2647833130a2f21f1`

## Result

**Measurement design.** The standardization is deterministic, so agent noise was removed by a **paired** design: the 004 agent was run 3× over the 19 papers and each paper's RAW parsed rows were saved (`preds/run{1,2,3}/*.json`); the SAME saved output was then scored two ways via `core.eval` — `raw` = 004's numeric-normalization only (reproduces 004), `std` = 004 + `standardize_row` (005). Both variants see identical LLM output, so the per-run `(std − raw)` delta is attributable to standardization alone. Driver: `run.py` (re-scoreable with `--rescore`, no LLM calls). `results.csv` is the std representative run (run 1).

**Headline Macro-F1 (3 runs, same saved outputs):**

| Variant | runs | mean ± spread |
| --- | --- | --- |
| raw (004-reproduced) | `[0.5492, 0.5755, 0.5361]` | **0.5536 ± 0.0164** |
| std (005) | `[0.5592, 0.5855, 0.5453]` | **0.5633 ± 0.0167** |
| **paired delta (std − raw)** | `[+0.0100, +0.0100, +0.0092]` | **+0.0097** |

Baseline (recomputed over the same 19 papers) = **0.2538**. 005 vs baseline = **+0.3095**. The 004 mean here (0.5536) sits just inside 004's own reported 0.560 ± 0.035 band — same agent, different sample of runs.

The +0.0097 macro lift is **smaller than the agent noise band (±0.016)** on the raw headline number — but the **paired** delta is essentially constant (`+0.0100, +0.0100, +0.0092`), i.e. deterministic and cleanly non-zero, because the design cancels agent noise. The macro number is diluted because only 3 of 20 fields move; the effect is concentrated, not broad.

**Per weak-field, before → after (representative run 1, raw → std):**

| Field | raw F1 | std F1 | Δ |
| --- | ---: | ---: | ---: |
| ccat_unit | 0.088 | **0.246** | **+0.158** |
| vmax_unit | 0.289 | 0.316 | +0.026 |
| c_const_unit | 0.588 | 0.603 | +0.015 |
| km_unit | 0.712 | 0.712 | 0.000 |
| vmax_value, c_max, all other 17 fields | — | — | 0.000 |

Only the three fields whose gold carries a micro-sign unit (`μg`, `μg/mL`, `μmol`, `μM min-1`, `μmol/s`) move; every other field is byte-identical before/after. `ccat_unit` — 004's single weakest field — is where the micro sign is densest, hence the +0.158.

**Diagnostic (raw preds vs gold) — classification of every weak-field mismatch:**

- **Representation-diff, FIXED (the only rule implemented): micro sign U+00B5 → U+03BC.** Gold uses GREEK SMALL LETTER MU (U+03BC) *exclusively and consistently* across all four unit columns — never MICRO SIGN (U+00B5), never ASCII `u` (verified on the subset). The agent emits both glyphs *inconsistently*: across the 3 saved runs, `standardize_row` rewrote **40 unit cells** — `µg`(U+00B5)→`μg`(U+03BC) ×22, `µg/mL`→`μg/mL` ×13, `µmol/s`→`μmol/s` ×3, `µmol`→`μmol` ×2 — every one toward gold's glyph. U+00B5 is the Unicode compatibility variant of U+03BC (`NFKC(U+00B5) == U+03BC`): same value, different bytes. Because gold *never* contains U+00B5, the rewrite is **monotonic-safe — it can only create a match or be neutral, never break one.**
- **Genuine extraction error, NOT fixable (left alone):** `vmax_value`/`c_max` mismatches are wrong/differently-reported numbers, and the scaling-factor units (`10-8 M s-1`) require knowing the paper's embedded factor — that is reading the answer, not re-encoding a representation. Untouched.
- **Gold-inconsistent, NOT chased (rejected as overfitting):** gold mixes HYPHEN-MINUS / MINUS SIGN / FIGURE DASH (`M s-1` / `M s−1` / `Ms‒1`), spaced vs unspaced (`M s-1` / `Ms-1`, `nM s-1` / `nMs-1`), case (`mg mL−1` / `mg/ml`), and even a stray trailing space (`μg ` ×2). No single canonical form matches all gold rows for the *same* unit, so normalizing any of these would fit a subset of the key, not standardize a representation. **Rejected.** (This is also why `vmax_unit` only gains +0.026: its micro cases get fixed, but `μM min⁻¹` still misses gold's `μM min-1` on the superscript/dash — deliberately not chased.)

**Honest representation-vs-overfitting breakdown:** 100% of the +0.0097 gain is the micro-sign rule, which is a provable Unicode true-equivalence aligned to a *consistent* gold convention. Zero of it comes from any meaning-mapping, gold-wording guess, or chasing an inconsistent gold convention. `standardize_row` touches only the four `*_unit` columns and only their micro code point; all other fields pass through unchanged, and numeric format was already canonicalized by 004's `str(float(x))`.

## Conclusion

**Keep — small but fully legitimate.** Principled representation-standardization lifted the targeted unit fields (`ccat_unit` +0.158, `vmax_unit` +0.026, `c_const_unit` +0.015 in run 1) for a deterministic **+0.0097 macro-F1** paired delta (`+0.0100, +0.0100, +0.0092` across runs), i.e. 005 ≈ **0.563 vs 004's 0.554** on the same outputs, **+0.310 over baseline 0.2538**.

The gain is **genuine true-equivalence**, not overfitting: the sole rule maps U+00B5 → U+03BC, a documented Unicode compatibility equivalence (`NFKC`), toward a gold convention that is 100% consistent (gold never uses U+00B5), making the rewrite monotonic-safe. It generalizes to any nanozymes paper because it canonicalizes *the model's own inconsistent micro encoding*, independent of the gold key.

It is **small** for two honest reasons, both worth stating: (1) macro-F1 averages 20 fields, so a fix touching 3 dilutes ~16×; (2) the micro sign is the *only* representation difference where gold is internally consistent — the larger remaining unit losses (dashes, spacing, scaling factors, the `vmax_unit`/`ccat_unit` long tail) are gold-inconsistent or genuine extraction errors and were correctly **rejected** as un-standardizable. So this is the full extent of what honest representation-normalization can recover here; squeezing more would require either fixing gold's own inconsistency (out of scope) or answer-fitting (forbidden). No rule risks fitting gold. **needs-followup** only on the extraction side (vmax magnitude/unit modelling), not on standardization.
