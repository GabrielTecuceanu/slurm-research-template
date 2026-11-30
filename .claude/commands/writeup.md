---
description: Write the results doc for an experiment block
argument-hint: <experiment id, e.g. E3>
---
Write `docs/$ARGUMENTS_RESULTS.md` from banked `results/*.json` (use `python tools/summarize.py`, not raw logs), in this order:
1. **Question** and the pre-registered threshold from `docs/$ARGUMENTS_PLAN.md`
2. **Setup**: git hash, exact `sbatch` line, config / identity, seeds
3. **Observations**: a table with n, mean ± sd, noise floor, each number tagged with its source file. Facts only.
4. **Interpretation**: what the numbers mean, what they do not show, measured vs inferred.
5. **Open questions / next experiments**
Write via temp file + size check. Do not commit.
