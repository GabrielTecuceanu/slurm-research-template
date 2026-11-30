---
description: Bring STATUS, QUEUE and the block notes in line with what is actually on disk
---

Update the project docs from facts, not from memory of the conversation. Do not change thresholds or budgets in any `docs/EXX_PLAN.md`.

1. **Gather facts** (cheap commands only): `git status --short` and `git log --oneline -10`; `ls tools exp tests`; `docs/QUEUE.md`; `ls results/digests results/*.json` (names only); `ssh <HOST> squeue -u <USER> -h -o %i,%j,%T` for jobs in flight. Read digests, never raw logs.
2. **`docs/STATUS.md`**: tick or untick every box by checking that the file or result really exists (verify the tree; do not recall). Update "Where it stands" in 2–4 lines. Add new open items you know about. Keep the user's F0 checklist as is unless a fact settles an item.
3. **`docs/QUEUE.md`**: statuses must match squeue and the digests (running but no job in squeue and a digest exists → done or failed). Do not submit anything.
4. **`docs/notes/<block>.md`** for blocks that changed: Jobs table, findings (observations with the source file; interpretations marked as such), Next. Link tables and digests instead of copying numbers.
5. **`docs/HANDOFF.md`**: only add reference numbers (e.g. determinism noise) and traps that are new; remove entries that are no longer true.
6. Show the diff summary (`git diff --stat docs`) and list anything you could not verify. No commit unless asked.
