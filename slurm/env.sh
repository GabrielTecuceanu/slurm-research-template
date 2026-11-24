# Sourced by every job. Never run directly.
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export ROOT
export DATA_DIR="${DATA_DIR:-$(dirname "$ROOT")/data}"         # sibling of the repo, not inside it
export HF_HOME="${HF_HOME:-$(dirname "$ROOT")/hf_cache}"       # model caches outside the repo (quota!)

# Secrets (e.g. HF_TOKEN) live in .env, which is gitignored.
[ -f "$ROOT/.env" ] && set -a && . "$ROOT/.env" && set +a

# VENV=.venv-other at submit time selects another environment.
. "$ROOT/${VENV:-.venv}/bin/activate"
cd "$ROOT"

# A failed step must fail the job, not pass silently.
set -euo pipefail
