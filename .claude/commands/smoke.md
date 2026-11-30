---
description: Prepare (not submit) the smoke and full sbatch lines for a driver
argument-hint: <exp driver, e.g. exp/example.sh>
---
For `$ARGUMENTS`: print the exact smoke line (`--time=00:10:00`, `smoke` mode) and the full line (array if per-seed),
with env vars and `EXPECT=` where relevant. Record both under "Planned jobs" in the active notes file. Do not submit.
