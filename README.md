# slurm-research-template

Template for research projects where Claude writes scripts, you submit them to SLURM, and Claude analyses the
results from disk. Conventions are in `CLAUDE.md`; failure modes are in `docs/CLUSTER_PITFALLS.md`.

Optional queue mode (`docs/QUEUE.md`, `/queue`, `/next-exp`, `/sync-docs`, `/handoff`, `tools/digest.py`): Claude submits planned jobs itself under the rules in `CLAUDE.md` §1. Off by default; see there to enable it.

## First run

1. "Use this template" on GitHub (or copy the folder), then fill in section 0 of `CLAUDE.md`.
2. Set `--account`, `--partition` (and `--exclude` if needed) in `slurm/job.sh` **and** `slurm/array.sh`, then
   run `bash slurm/check_sync.sh` to confirm the two headers match.
3. On the cluster login node: `bash slurm/setup.sh`, then `cp .env.example .env`.
4. Verify the environment: `sbatch -J verify --time=00:05:00 slurm/job.sh bash slurm/verify.sh`
   and read `slurm/logs/verify-<id>.out` for `kernel ok`.
5. Smoke the example: `sbatch -J smoke --time=00:10:00 slurm/job.sh bash exp/example.sh smoke`.
6. Copy `exp/example.sh` and `tools/example_tool.py` for your first real experiment.

Steps 1, 2 and 6 are the only things to adapt; everything else should stay identical across projects.

Git: the template assumes a git repo (`git init` if you copied the folder rather than using GitHub). Without git the
job header prints `git=none` and sidecars record `commit`/`dirty` as `null` (unknown, not clean).
