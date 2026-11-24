#!/bin/bash
# One-time environment build. Run on the login node (pip is allowed there):  bash slurm/setup.sh
# VENV=.venv-other REQ=requirements/other.txt bash slurm/setup.sh   for a second, incompatible stack.
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$ROOT"
VENV="${VENV:-.venv}"
REQ="${REQ:-requirements/base.txt}"

python3 -m venv "$VENV"
. "$VENV/bin/activate"
# --no-cache-dir: the pip cache counts against the home quota.
pip install --no-cache-dir --upgrade pip
pip install --no-cache-dir -r "$REQ"
echo "Done. Next: sbatch -J verify --time=00:05:00 slurm/job.sh bash slurm/verify.sh"
