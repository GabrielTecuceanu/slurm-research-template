#!/bin/bash
# One job per seed, in parallel. Same header as job.sh except --output (check: bash slurm/check_sync.sh).
# Log: slurm/logs/<name>-<arrayjob>_<task>.out. SEEDS is always the array index; a SEEDS on the submit line is ignored.
#   sbatch -J x --array=0-5 slurm/array.sh bash exp/example.sh seeds
# Drivers must skip banked results, so re-submitting an array is idempotent.
#SBATCH --account=CHANGE_ME
#SBATCH --partition=CHANGE_ME
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=12:00:00
#SBATCH --output=slurm/logs/%x-%A_%a.out
##SBATCH --exclude=node01

. "$SLURM_SUBMIT_DIR/slurm/env.sh"
export PYTHONUNBUFFERED=1
[ -z "${SEEDS:-}" ] || echo "WARNING: SEEDS=$SEEDS from the submit line ignored; using array index $SLURM_ARRAY_TASK_ID"
export SEEDS=$SLURM_ARRAY_TASK_ID

echo "job=${SLURM_ARRAY_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} node=$(hostname) start=$(date -Is)"
echo "cmd=$* SEEDS=$SEEDS"
echo "git=$(git rev-parse --short HEAD 2>/dev/null || echo none) dirty=$(git status --porcelain -- . ':(exclude)results' 2>/dev/null | wc -l)"
nvidia-smi -L 2>/dev/null || echo "NO VISIBLE GPU"

"$@"

echo "end=$(date -Is)"
