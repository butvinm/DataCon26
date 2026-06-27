# ChemX extraction — DataCon'26 solution

A system that extracts structured chemical data from scientific paper PDFs and **beats the ChemX single-agent baseline** on the cocrystals domain. It is built as a stream of small, scoped experiments scored against a frozen, ChemX-faithful bench, so every reported gain is attributable to a technique and not to a moved ruler.

The original task specification (in Russian) is preserved verbatim in [`docs/TASK.md`](./docs/TASK.md).

## Results

All numbers are measured with `core/eval.py`, a faithful port of ChemX's scorer that reproduces the published per-field metrics to ~1e-16 — so the comparison against the baseline is honest, not approximate. Because the system runs on open-access PDFs we could source, metrics are reported over a **frozen open-access subset** per domain, and the baseline is **recomputed over that same subset** (not the paper's full-set number) for an apples-to-apples delta.

| Domain     | Subset         | Our Macro-F1      | Subset baseline | Delta      | Status                          |
| ---------- | -------------- | ----------------- | --------------- | ---------- | ------------------------------- |
| Cocrystals | 9 open-access  | **0.478 ± 0.001** | 0.345           | **+0.133** | Shipped — baseline beaten       |
| Nanozymes  | 19 open-access | —                 | 0.2538          | —          | Bench-ready, experiment pending |

- **Cocrystals (shipped):** Macro-F1 **0.478 ± 0.001** vs the **0.345** subset-recomputed single-agent baseline (**+0.133**, ~38% relative), measured over 3 runs on a 9-paper open-access subset — far outside the ±0.001 run-to-run noise band. Note the 0.345 is the baseline recomputed over the 9 sourced open-access papers, not ChemX's full-set published 0.296.
- **Nanozymes (bench-ready):** the scorer reproduces ChemX's published **0.164** to ~1e-16, a 19-paper open-access subset is frozen, and the subset baseline is **0.2538**. The extraction experiment for this domain is not yet run.

The ChemX-published full-set single-agent baselines this task asks us to beat are listed in [`docs/TASK.md`](./docs/TASK.md) (cocrystals 0.296, nanozymes 0.164).

## How it works

A paper PDF flows through a fixed pipeline:

```
paper.pdf
   │
   ▼  docling parse  (OCR off, table structure on; born-digital papers → markdown)
   │
   ▼  hermetic `claude -p` agent  (claude-sonnet-4-6, one call/paper, firm JSON-output prompt)
   │
   ▼  JSON rows  (exactly the domain's scored schema columns)
   │
   ▼  PubChem name→SMILES resolution + RDKit canonicalization  (cocrystals)
   │
   ▼  structured records → table / CSV
```

**Hermetic agent.** The extraction LLM is Claude Code in headless mode (`claude -p`), the only model access available. `core/agent.py` runs it **isolated** from the developer's `~/.claude/` and this repo's `.claude/`/`CLAUDE.md`: a temp `CLAUDE_CONFIG_DIR` containing **only** a copy of the OAuth credential, a clean sandbox cwd outside the repo tree, and `--setting-sources ""`. No global hooks, skills, MCP, or project instructions leak into the agent, so an extraction is reproducible on a judge's machine. The agent is an LLM and therefore nondeterministic by design — we report mean ± spread rather than a single number.

**The key insight (name→SMILES).** Cocrystal gold SMILES are figure-sourced — annotators read structures off charts/figures/schemes — so a text-only agent that is forbidden from inventing SMILES from figures literally cannot emit them, and those fields score ~0 for both us and the baseline. But the agent names the drug and coformer well, and a **name resolves deterministically to a structure**: `solution/extractor.py` resolves each extracted compound name via PubChem PUG-REST and RDKit-canonicalizes the result. Guardrails: resolve only when a name is actually present, never invent on lookup failure (leave `NOT_DETECTED`), and cache lookups. This lit up both SMILES fields (`SMILES_drug` 0→0.444, `SMILES_coformer` 0→0.625) and is what carries the domain past baseline.

**The frozen bench.** `core/eval.py` is the only scorer — a faithful port of ChemX's `metric_calc.py` (per-article, column-wise multiset string matching; Macro-F1 = mean per-field F1). `core/baseline.py` recomputes the single-agent baseline over the **same** frozen subset, so a reported delta compares two systems on one ruler and one paper set. See [`core/README.md`](./core/README.md) for the bench's faithfulness guarantees and a deliberate gold/prediction asymmetry it inherits from ChemX.

## Setup & run

### Install

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt
```

### Auth

The extractor drives `claude -p`, so it needs a logged-in Claude Code (`claude login`) — the credential lives at `~/.claude/.credentials.json`. The hermetic runner copies **just that credential** into an isolated config dir; it never reads or mutates your global Claude Code setup.

### Web UI

```
PYTHONPATH=. .venv/bin/streamlit run app/streamlit_app.py
```

Upload a cocrystals paper PDF → it is parsed with docling, extracted with the shipped recipe, and shown as a table with a CSV download.

### Reproduce the bench validation

Prove `core/eval.py` reproduces ChemX's published scorer to ~1e-16 (cocrystals → 0.2956 ≈ published 0.296; nanozymes → 0.164038 ≈ published 0.164):

```
.venv/bin/python -m scripts.validate_eval --dataset cocrystals
.venv/bin/python -m scripts.validate_eval --dataset nanozymes
```

### Assemble an eval set (data-prep, not part of the task)

PDF sourcing is **not** part of the task — the system is given a PDF. To assemble a local eval set for self-scoring, `scripts/fetch_pdfs.py` fetches open-access PDFs by DOI (Unpaywall) into `core/cache/pdfs/`, and `scripts/prepare_papers.py` parses them and freezes the subset that parses. Publishers often bot-block datacenter IPs; whatever can't be fetched is listed for manual drop-in. PDFs are user-provided.

```
.venv/bin/python -m scripts.fetch_pdfs --dataset cocrystals
.venv/bin/python -m scripts.prepare_papers --dataset cocrystals
```

## Repo structure

```
core/          # frozen ChemX-faithful bench — import-only (eval.py scorer, baseline.py, papers.py docling parse, agent.py hermetic runner)
solution/      # the shipped extractor (winning experiment 003, promoted) + per-domain prompts
app/           # Streamlit web UI: upload PDF → table + CSV
experiments/   # the research ledger: 001/002/003 + the global README ledger and contract template
scripts/       # validate_eval, fetch_pdfs, prepare_papers (bench validation + data-prep)
tests/         # gold fixtures + tests
metrics/       # ChemX published single-agent per-field metrics (the numbers to beat)
docs/          # TASK.md — the original task spec, verbatim
```

## Experiment workflow

The solution was not built directly — it grew through scoped **experiments**, each a single measurable variation (reproduce the baseline, try a technique, swap a model) defined before it runs and scored on the frozen bench. Each lives in its own disjoint `experiments/NNN-slug/`, records the `main` commit it forked from, and contributes one row to the global ledger in [`experiments/README.md`](./experiments/README.md). The shipped cocrystals recipe is experiment 003 (001 proved the hermetic JSON path, 002 falsified naive SMILES canonicalization and diagnosed the figure-sourced-SMILES problem, 003 added name→SMILES resolution and won). The full rules — the hermetic runner, invariants, and lifecycle — are in [`CLAUDE.md`](./CLAUDE.md).

## Limitations (honest)

- **Subset-based metrics.** Numbers are over frozen open-access subsets (9 cocrystals, 19 nanozymes), not the full ChemX open-access sets. Scaling subsets up is the next step before final claims.
- **Depends on a Claude Code subscription.** Extraction shells out to `claude -p`; it needs a logged-in Claude Code, not a per-token API key.
- **Agent nondeterminism.** The extractor is an LLM agent, so outputs vary run to run. We report mean ± spread and trust only deltas larger than the measured noise band (±0.001 on cocrystals).
- **One domain fully shipped.** Cocrystals is shipped and wins; nanozymes is bench-ready (scorer validated, subset frozen, subset baseline 0.2538) but its extraction experiment has not been run yet.
