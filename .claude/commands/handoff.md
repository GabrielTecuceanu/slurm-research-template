---
description: Prepare the repo so the session can be cleared (/clear) and resumed cold
---

Make sure nothing needed later exists only in this conversation. Then tell the user it is safe to `/clear`.

1. Run the `/sync-docs` steps first (facts from disk, STATUS/QUEUE/notes consistent).
2. **Rewrite `docs/HANDOFF.md`** so a fresh session can resume with no other context:
   - **In flight:** job ids, names, what each should produce, expected finish, the queue entry id. Say whether `/next-exp` should resume at the wait step.
   - **Resume here:** the single next action, with the exact command or file, and anything half-done (uncommitted files, a test that fails and why).
   - **Decisions made this session** that are not in the `docs/EXX_PLAN.md` of the block or code comments (what was chosen and why, in one line each).
   - **Reference numbers** and **traps** that cost time (keep existing true ones).
   - **Open questions for the user.**
3. Check for loose ends: `git status --short` (list uncommitted work, do not commit), failing tests (`pytest -q`), TODOs you left in code, files still being written by running jobs.
4. Verify that `CLAUDE.md`, `STATUS.md` and `HANDOFF.md` together tell a cold start what to read first and what to do next. Fix gaps.
5. Reply with 5 lines at most: what is in flight, what to do first after `/clear`, anything uncommitted, and "safe to /clear".
