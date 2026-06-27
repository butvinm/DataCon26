---
name: new-experiment
description: Start one or more scoped experiments for the DataCon'26 extraction task. Use when the user wants to try a technique, reproduce the baseline, swap a model, apply a technique to a new domain, or combine winners — anything framed as "run an experiment", "try X on domain Y", "spin up experiments". Creates branch exp/NNN-slug + a worktree under .worktrees/, scaffolds experiments/NNN-slug/ from the contract template, and dispatches a subagent scoped to the worktree. Supports starting several in parallel.
---

# new-experiment

Orchestrator skill. Run from `main`. Read `CLAUDE.md` first if not already in context — the invariants there govern everything below.

## Preconditions

1. Confirm current branch is `main` and the working tree is clean (`git status --short`). If not, stop and tell the user.
2. Confirm each experiment has a precise **Scope**, **Goal/hypothesis**, and **Domain(s)** before doing anything. If the user's request is vague, ask one clarifying question to pin the single metric the experiment should move. Never start an undefined experiment.

## Steps (per experiment)

1. **Pick the number.** `NNN` = highest existing `experiments/NNN-*` plus one, zero-padded to 3 digits. Choose a short kebab-case `slug`.
2. **Branch + worktree.** From clean `main`:
   ```
   git worktree add -b exp/NNN-slug .worktrees/NNN-slug
   ```
   This creates branch `exp/NNN-slug` checked out at `.worktrees/NNN-slug/`.
3. **Scaffold.** Inside the worktree, copy `experiments/TEMPLATE.md` to `experiments/NNN-slug/README.md` and fill **Scope**, **Goal/hypothesis**, **Domain(s)**, and **Base** (current `main` SHA from `git rev-parse main`). Leave Result/Conclusion as placeholders. Commit just this scaffold inside the worktree:
   ```
   git -C .worktrees/NNN-slug add experiments/NNN-slug/README.md
   git -C .worktrees/NNN-slug commit -m "exp/NNN-slug: scaffold contract"
   ```
4. **Dispatch the subagent.** Launch a Claude Code subagent (Agent tool, `general-purpose`) with a prompt that:
   - States the **absolute path** of the worktree and orders it to work **only** inside `experiments/NNN-slug/` within that worktree.
   - Restates the invariants: import from `core/` but never modify it; score only via `core.eval` on the frozen eval subset; produce `results.csv`; do not touch any other experiment or `experiments/README.md`.
   - Hands it the Scope / Goal / Domain.
   - Requires it to fill **Result** and **Conclusion** in its README and commit everything in the worktree before returning, then report the final Macro-F1 delta.
     To start several experiments in parallel, create all worktrees first, then dispatch the subagents in a single message (multiple Agent tool calls).

## After dispatch

Report to the user: experiment numbers, slugs, worktree paths, and that they are running. Do **not** merge here — closing out an experiment is the `finish-experiment` skill's job, run after the subagent reports back and the user is satisfied with the result.
