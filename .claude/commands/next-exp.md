---
description: Submit the next queued experiment on the cluster, wait, digest the result, update the docs
---

Run the next experiment from `docs/QUEUE.md` end to end. Follow these steps in order and stop at the first failure.

1. **Read state.** Read `CLAUDE.md` §0 and §1, `docs/QUEUE.md`, `docs/STATUS.md`. If a queue entry is `running`, resume at step 4 for it instead of submitting a new one.
2. **Pick.** The first `todo` entry whose `needs` are all `done`. If none, say why (empty queue, or blocked on what) and stop. Check the entry: `--time` ≤ 12:00:00, GPU count as intended, a `smoke` entry is `done` before its real entry. If not, fix the queue or ask.
3. **Check capacity and submit.**
   - `ssh <HOST> squeue -u <USER> -h -o %i,%j,%T`. If 2 or more jobs of ours are running or pending, stop and report; do not submit a third.
   - Submit with `ssh <HOST> 'cd <REPO> && <sbatch line>'` (the only call that is not pre-allowed: it prompts) (the repo on the cluster is this mount). Capture the job id(s) from `Submitted batch job N`.
   - Mark the entry `running`, write the job ids into the table. Never `scancel`; never touch jobs that are not ours.
4. **Wait.** Run in the background (so no tokens are spent while waiting):
   `until [ -z "$(ssh <HOST> squeue -h -j IDS 2>/dev/null)" ]; do sleep 120; done`
   with IDS the comma-separated job ids. An ssh failure also gives empty output, so check the ssh exit status and keep waiting on errors. If the wait outlasts your turn, tell the user the job ids and stop; `/next-exp` resumes from step 4.
5. **Sacct, then digest.**
   - `ssh <HOST> sacct -n -P -j IDS -o JobID,JobName,State,Elapsed,ExitCode > results/digests/<name>.sacct` (create the dir if needed).
   - `python tools/digest.py <name> --jobs <ids> --sacct results/digests/<name>.sacct <the entry's digest args>`. Files are visible through the mount; if a result is missing, wait 30 s once (sshfs lag) and re-run.
6. **Read only the digest** (`results/digests/<name>.txt`). If the verdict is PROBLEM: open at most the first failing log with `python tools/parse_log.py <log>`, diagnose, and either fix the code and set the entry back to `todo` (add the cause to `docs/CLUSTER_PITFALLS.md` if it cost more than an hour), or mark `failed` and tell the user. TIMEOUT on a resumable step: set back to `todo` unchanged (it resumes); do not loop more than twice.
7. **Update the docs** (concise; link files, do not copy numbers): entry status `done`/`failed` in `docs/QUEUE.md`; `docs/notes/<block>.md` (Jobs table, findings as observations with source file, interpretations marked); `docs/STATUS.md` (tick boxes); `docs/HANDOFF.md` (reference numbers, traps). Judge findings against the thresholds in the block's `docs/EXX_PLAN.md`; do not change thresholds.
8. **Report** in a few lines: what ran, verdict, the key numbers, what `/next-exp` will run next.

Rules: never print harmful response text; use digests and labels. Do not run anything heavy on the login node (digest and parse_log are fine). Stop and ask for anything not covered here.
