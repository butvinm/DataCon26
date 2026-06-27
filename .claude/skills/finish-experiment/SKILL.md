---
name: finish-experiment
description: Close out a finished DataCon'26 experiment — merge its branch back to main and update the global ledger. Use when an experiment subagent has reported back and the user wants to land it, "merge the experiment", "finish exp NNN", "wrap up the experiments". Verifies the contract is complete, merges exp/NNN-slug into main with --no-ff, removes the worktree, and synthesizes the experiments/README.md ledger. Handles one or several at once.
---

# finish-experiment

Orchestrator skill. Run from `main`. Read `CLAUDE.md` first if not already in context.

## Steps (per experiment)

1. **Verify completeness.** In the worktree branch, confirm `experiments/NNN-slug/README.md` has filled **Result** and **Conclusion** sections and that `experiments/NNN-slug/results.csv` exists. If not, the experiment is not done — stop and report what's missing rather than merging a half-finished experiment.
2. **Confirm the working tree is committed.** `git -C .worktrees/NNN-slug status --short` must be clean. If there are uncommitted changes, ask the user before discarding or committing them.
3. **Merge to main.** From `main` (clean):
   ```
   git merge --no-ff exp/NNN-slug -m "Merge exp/NNN-slug: <one-line result>"
   ```
   Because experiments are disjoint subdirs this should never conflict. The single file that _would_ conflict — `experiments/README.md` — is intentionally never touched in worktrees, so it won't.
4. **Tear down the worktree.**
   ```
   git worktree remove .worktrees/NNN-slug
   ```
   Keep the branch `exp/NNN-slug` (the experiment record); do not delete it.

## Synthesis (after all merges in this wave)

Update `experiments/README.md` directly on `main` — this is the orchestrator-only step:

1. Add one row per experiment to the **Summary** table: number, slug, domain(s), goal, `base → exp` Macro-F1, and decision (keep / discard / needs-followup).
2. Update **Conclusions & next actions**: what worked, what didn't, which techniques are worth combining, and the recommended next experiment(s). This is the thinking that feeds the next `new-experiment` wave.
3. If `core/eval.py` or the eval subset changed in this wave, add a line to the eval-change log note at the top.
4. Commit:
   ```
   git add experiments/README.md
   git commit -m "ledger: summarize exp NNN[, MMM...] and next actions"
   ```

## After

Report the merged experiments, their Macro-F1 deltas vs baseline, and the recommended next action to the user.
