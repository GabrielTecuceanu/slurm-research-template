# Queue

Planned cluster jobs, in order (optional "queue mode", CLAUDE.md §1). `/next-exp` submits the first `todo` entry whose `needs` are `done`, over `ssh <HOST>`.
Rules: at most `<N>` jobs running or pending at once; `--time` within the account's MaxWall (resumable steps, so a TIMEOUT is re-queued, not lost); a
`smoke` entry must be `done` before the real entry of the same block. Entries are written by Claude, one row each.

Columns: `id` | `status` (todo, running, done, failed) | `needs` (ids, or -) | `sbatch` (run from the repo root on the cluster, always with `-J`) | `digest` (arguments for `python tools/digest.py`, after the name) | `job ids` | `notes` (link to docs/notes/<block>.md)

| id | status | needs | sbatch | digest | job ids | notes |
| -- | ------ | ----- | ------ | ------ | ------- | ----- |
