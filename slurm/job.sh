#!/bin/bash
# The ONE entry point for every job. Submit from the repo root:
#   sbatch -J name [--time=..] slurm/job.sh <command...>      (arrays: use slurm/array.sh, not --array here)
#   sbatch -J smoke --time=00:10:00 slurm/job.sh bash exp/example.sh smoke
# Keep the #SBATCH header identical to slurm/array.sh (check: bash slurm/check_sync.sh).
# CLI options override the #SBATCH lines below. An --exclude on the CLI REPLACES the one here: re-list bad nodes.
#SBATCH --account=CHANGE_ME
#SBATCH --partition=CHANGE_ME
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=12:00:00
#SBATCH --output=slurm/logs/%x-%j.out
##SBATCH --exclude=node01        # uncomment and fill; say WHY in a comment (job ids, symptoms)

# Anchor on the submit dir: SLURM copies this script to a spool dir, so $(dirname "$0") is not the repo.
. "$SLURM_SUBMIT_DIR/slurm/env.sh"

# Batch stdout is block-buffered; without this a long log looks frozen.
export PYTHONUNBUFFERED=1

echo "job=${SLURM_JOB_ID:-} node=$(hostname) start=$(date -Is)"
echo "cmd=$*"
echo "git=$(git rev-parse --short HEAD 2>/dev/null || echo none) dirty=$(git status --porcelain -- . ':(exclude)results' 2>/dev/null | wc -l)"
nvidia-smi -L 2>/dev/null || echo "NO VISIBLE GPU"

"$@"

echo "end=$(date -Is)"
