# DataCon'26 — Project Guide

This repo solves the DataCon'26 final task: extract structured chemical data from scientific PDFs and beat the ChemX single-agent baseline on at least one domain. The full task spec is in `README.md`; the baseline per-field metrics to beat are in `metrics/*.csv`.

We do not build "the solution" directly. We build it through a stream of small, scoped **experiments**, and the experiment trail itself is the primary artifact until a final solution emerges.

## What we're building (substrate)

The shipped solution is an **AI agent that extracts records from a paper**, driven by `claude -p` (Claude Code headless) — the only LLM access we have. The agent is a bundle of **prompts + skills + tools (+ hooks)**, runnable as `claude -p "Extract <domain> from this paper"`, and packageable as a Claude Code plugin for the live demo. It is an LLM agent, so it is **nondeterministic by design** — that is expected and fine.

Three distinct roles, never to be conflated:

| Layer                       | What it is                                                        | Shipped?                             |
| --------------------------- | ----------------------------------------------------------------- | ------------------------------------ |
| **Dev/orchestration agent** | Claude Code subagents on worktrees that write and run experiments | No — our lab equipment               |
| **Extraction agent**        | the `claude -p`-driven prompts/tools/skills bundle = the solution | **Yes** — scored + behind the web UI |
| **Experiment**              | one concrete version of the extraction agent + its results        | Accumulated in `experiments/`        |

What ties it to the bench is one **uniform contract** every experiment satisfies:

```python
# experiments/NNN-slug/extract.py
def extract(paper, domain) -> list[dict]:   # rows matching the domain schema
    ...                                       # body shells out to `claude -p`
```

`core` feeds each paper in the frozen eval subset to `extract()`, collects predicted rows, and scores them with `core.eval`. The contract is the invariant; **what lives inside `extract()` (the prompt, the tools, the agent loop) is exactly what experiments vary.** The contract does not ask the agent to be deterministic — only to be callable under a fixed bench so a Macro-F1 delta is attributable to the technique and not to a changed ruler.

Getting clean, schema-valid rows out of `claude -p` (which returns free-form text inside its JSON envelope) is the central engineering problem — solved via a firm output contract in the prompt and/or a schema-enforcing tool the agent must call.

### Hard rule: the extraction `claude -p` runs hermetically

The extraction agent must be **isolated from both the developer's global `~/.claude/` and this project's `.claude/` + `CLAUDE.md`**. Otherwise the user's global hooks (e.g. the mandatory-skill-activation `UserPromptSubmit` hook) inject text into every extraction, our own orchestration skills/instructions leak into the agent, and the result stops being reproducible on a judge's machine. The agent runs with _only_ its experiment's prompt/tools/config. **Verified recipe** (implemented in `core/agent.py`, empirically tested):

- **Env:** `CLAUDE_CONFIG_DIR=<temp dir>` containing **only** a copy of `~/.claude/.credentials.json`. The temp dir has no settings/hooks/skills/MCP/plugins/CLAUDE.md, so none load — but auth still resolves (credentials are OAuth in that file). Do **not** wipe creds; copy them.
- **cwd:** run in a clean temp sandbox **outside this repo tree**, so no project `.claude/` or `CLAUDE.md` is discovered (discovery walks up from cwd; cwd is the only lever).
- **Flags:** `--setting-sources ""`, `--strict-mcp-config` (+ `--mcp-config` only if the experiment needs tools), `--allowedTools ...` (not `--tools`), `--permission-mode bypassPermissions` (non-interactive), `--output-format json`, `--max-turns N`, optional `--system-prompt`/`--model`.
- **Do NOT use `--bare`:** it strips auth → "Not logged in" (verified). Isolation comes from the creds-only config dir + cwd sandbox + the flags above, not from `--bare`.
- **Caveats:** enterprise/managed settings can't be bypassed. Verified isolation: the global skill-activation hook does not reach the agent. Experiments call `core.agent.run_claude()`; they never shell out to `claude` directly.

## The experiments workflow

An **experiment** is any single scoped variation with a precise goal: reproduce the baseline, try a technique, swap a model, apply a known-good technique to a new domain, combine winners. Each experiment is defined _before_ it runs (Scope + Goal + Domain fixed up front) so success is a single measurable metric delta against the baseline.

Experiments are **append-only**. Each lives in its own disjoint subdirectory `experiments/NNN-slug/` and never edits another experiment's files or the shared core. Because subdirectories don't overlap, merging experiment branches back to `main` is conflict-free. `main` accumulates the entire research trail.

### Roles

- **Orchestrator** — you, working on `main`. Defines experiments, spins up worktrees, dispatches subagents, merges results back, and synthesizes the global ledger. Use the `new-experiment` and `finish-experiment` skills.
- **Experiment subagent** — a Claude Code subagent working inside one worktree on branch `exp/NNN-slug`. It has a narrow mandate: implement `extract()` (the prompt/tools/config variation), score it via `core.harness` + `core.eval`, fill in its own `experiments/NNN-slug/README.md`, commit. It never touches `core/`, never touches another experiment, never edits the global ledger.

### Repo structure

```
core/                       # frozen shared bench — import-only for experiments
   data.py                  # ChemX loading from HF, frozen eval-subset selection
   eval.py                  # Precision / Recall / Macro-F1 — the ONLY scorer
   harness.py               # runs an experiment's extract() over the eval subset → results.csv
   cache/                   # cached PDF parses + image captions (keyed by DOI + content hash)
   baselines/               # the metrics/*.csv numbers to beat, loadable for comparison
experiments/
   README.md                # global ledger — orchestrator-owned, updated only on main post-merge
   TEMPLATE.md              # the experiment contract template
   NNN-slug/
      extract.py            # implements extract(paper, domain) -> rows by invoking `claude -p`
      prompt.md             # the extraction prompt(s) the agent runs with
      tools/                # optional MCP/tools the agent may call (e.g. SMILES validator)
      config.yaml           # model, max-turns, allowed-tools and other knobs
      README.md             # the filled contract + results + conclusion
      results.csv           # per-field metrics, written by core.eval via core.harness
.worktrees/                 # transient git worktrees for in-flight experiments (gitignored)
```

## Invariants (do not violate)

1. **`core/` is frozen during experiments.** Experiments import it; they never modify it. If an experiment needs a core change, stop and make it a deliberate trunk change on `main` (see Core evolution).
2. **`core.eval` is the only scorer.** Every experiment exposes `extract(paper, domain) -> rows`; `core.harness` runs it over the shared frozen eval subset and `core.eval` produces `results.csv`. No experiment computes its own F1. This is what makes deltas comparable and "beat the baseline by X" meaningful.
3. **Experiments are disjoint and append-only.** One experiment = one new `experiments/NNN-slug/` subdir. Never edit files outside it.
4. **The orchestrator owns `experiments/README.md`.** Subagents never touch it. It is updated on `main` after merging, as the synthesis step.
5. **Every experiment records its Base commit SHA** so it is reproducible regardless of later core changes.
6. **Define before run.** Scope + Goal + Domain are written into the experiment README before the subagent starts work.

## Experiment contract

Every `experiments/NNN-slug/README.md` has these fixed sections (see `experiments/TEMPLATE.md`):

- **Scope** — exactly what varies, one sentence.
- **Goal / hypothesis** — the specific metric expected to move, vs which baseline number.
- **Domain(s)** — which ChemX dataset(s).
- **Base** — the `main` commit SHA this forked from.
- **Result** — per-field Macro-F1 table vs baseline, produced by `core.eval`.
- **Conclusion** — did the hypothesis hold? keep / discard / needs-followup.

## Lifecycle

1. **Start** (`new-experiment` skill): orchestrator picks the next `NNN`, creates branch `exp/NNN-slug` + worktree under `.worktrees/`, scaffolds the experiment subdir from the template with Scope/Goal/Domain filled, commits the scaffold, then dispatches a subagent scoped to the worktree's absolute path. Multiple experiments can be started and run in parallel.
2. **Run**: the subagent implements `extract()` (prompt/tools/config), runs `core.harness` to score via `core.eval`, fills Result + Conclusion, commits inside the worktree.
3. **Finish** (`finish-experiment` skill): orchestrator verifies the experiment is complete (Result + Conclusion present, `results.csv` exists), merges `exp/NNN-slug` into `main` with `--no-ff`, removes the worktree, then updates `experiments/README.md` with a one-row summary, the conclusion, and the recommended next action.

## Core evolution

Core changes are **not** experiments. They happen deliberately on `main`, are rare, and should be batched. When `core/eval.py` or the eval subset changes, the absolute numbers of past experiments become stale — that is accepted. What stays valid is each experiment's **delta vs the baseline computed with the core it recorded** (hence the Base SHA). Note any eval change at the top of `experiments/README.md`.

## Living dev infrastructure vs. the frozen bench

Two layers evolve at different speeds — do not confuse them:

- **Frozen (the measurement bench):** `core/` and especially `core/eval.py` + the eval subsets. Changed only via deliberate, rare trunk updates (see Core evolution). Stability here is what makes deltas honest.
- **Living (the dev infrastructure):** **this `CLAUDE.md`, the `.claude/` skills, and the roadmap.** The orchestrator may and _should_ update these on `main` as understanding deepens — refine the workflow, fix or add a skill (e.g. an agent-runner skill), correct a rule, re-plan. This is expected, not a violation of "frozen": the _bench_ is frozen, the _tooling and plan_ are not. Use the `workflow:learn` skill to capture durable knowledge into `CLAUDE.md`. Keep such changes as their own commits, separate from experiment merges.

## Roadmap

The long-horizon strategic plan (phases toward the deliverables, domain targets, milestones) lives in `experiments/README.md` under **Roadmap** — a living document updated as experiments conclude. Consult it to know what the current phase is and what comes next; this `CLAUDE.md` holds the _rules_, the roadmap holds the _plan_.

## Reproducibility of measurement & cost

The agent is nondeterministic and `claude -p` runs against a **flat Claude Code subscription** — the **marginal cash cost of a run is ~$0** (the `total_cost_usd` that `claude -p` reports is the _equivalent_ pay-per-token price, not an actual charge). **Usage limits are very large and are NOT a binding constraint** for this project: we can run many papers, at high parallelism, for a long time, and repeat runs freely. The real costs are only **wall-clock** and the per-call **900s timeout**. We can't make the agent deterministic, so we freeze everything around it so a Macro-F1 delta is attributable to the technique, not to noise or a changed ruler:

- **Frozen eval subset** per domain, committed in `core/data.py` / `core/subsets/`. Small subsets (~8–10 papers) are a **fast-iteration convenience, not a quota necessity** — keep them small while developing for quick turnaround, but **scale up freely toward the full sourceable OA set for final numbers** (usage limits won't stop you). Pin the subset so the ruler stays stable.
- **Parallelize aggressively.** `HARNESS_CONCURRENCY` can be raised well above the default 4 (we routinely use 10+); many concurrent `claude -p` calls are fine. Independent experiments can also run in parallel. The only real ceiling is local CPU/wall-clock, not the subscription.
- **Pin the ruler**: same eval papers, same gold, same `core.eval`, pinned prompt + `--model` per experiment.
- **Quantify residual variance**: prefer **N≥3 runs** of the eval subset and report mean ± spread (cheap here — limits aren't a concern). **Trust only deltas bigger than the noise band** — a +0.02 within jitter is not a win; +0.15 over a 0.034 baseline is. A single N=1 run is acceptable only for a quick decisive-delta check; re-run for the noise band before final claims.
- **Cache expensive intermediates** (PDF→markdown parses, image captions) in `core/cache/` keyed by DOI + content hash — this is about avoiding slow re-parsing (docling is CPU-heavy), not about saving quota.

These are starting defaults, not laws — revisit subset size, concurrency, and run count as the work matures.
