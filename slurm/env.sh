# Sourced by every job. Never run directly.
# Fail early: set -e/pipefail first, so a missing venv or a failed activate stops the job instead of falling back to
# the system Python. -u is enabled after `activate` (some activate scripts are not -u safe).
set -eo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export ROOT
export DATA_DIR="${DATA_DIR:-$(dirname "$ROOT")/data}"         # sibling of the repo, not inside it

# Everything large lives in /tmp/$USER (no quota). Home is 50 GB: a 30B-parameter model alone is ~61 GB, and a full quota
# kills the process without a traceback. Do not point any of these back into home.
SCRATCH="${SCRATCH:-/tmp/${USER:-$(id -un)}}"
export SCRATCH
export HF_HOME="$SCRATCH/hf"
export HF_HUB_CACHE="$HF_HOME/hub"
export HF_DATASETS_CACHE="$SCRATCH/hf_datasets"
export HF_XET_CACHE="$HF_HOME/xet"
export TRITON_CACHE_DIR="$SCRATCH/triton"
export TORCHINDUCTOR_CACHE_DIR="$SCRATCH/inductor"
export TORCH_HOME="$SCRATCH/torch"
export XDG_CACHE_HOME="$SCRATCH/xdg"
export PIP_CACHE_DIR="$SCRATCH/pip"
export TMPDIR="$SCRATCH/tmp"
mkdir -p "$HF_HUB_CACHE" "$HF_DATASETS_CACHE" "$HF_XET_CACHE" "$TRITON_CACHE_DIR" \
         "$TORCHINDUCTOR_CACHE_DIR" "$TORCH_HOME" "$XDG_CACHE_HOME" "$PIP_CACHE_DIR" "$TMPDIR"

# Practical determinism (CLAUDE.md §4 item 8): not bit-exact; enable stricter kernels per model only where a measured noise floor demands it.
export CUBLAS_WORKSPACE_CONFIG=":4096:8"
export PYTHONHASHSEED=0

# Secrets (e.g. HF_TOKEN) live in .env, which is gitignored.
[ -f "$ROOT/.env" ] && set -a && . "$ROOT/.env" && set +a

# VENV=.venv-other at submit time selects another environment.
VENV_DIR="$ROOT/${VENV:-.venv}"
[ -x "$VENV_DIR/bin/python" ] || { echo "venv missing: $VENV_DIR (run slurm/setup.sh)" >&2; exit 1; }
. "$VENV_DIR/bin/activate"
cd "$ROOT"

set -u
