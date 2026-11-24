#!/bin/bash
# job.sh and array.sh must carry the same #SBATCH header (except --output). Run after editing either:  bash slurm/check_sync.sh
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
hdr () { grep -E '^#{1,2}SBATCH' "$1" | grep -v -- '--output' | sed -E 's/[[:space:]]+#.*$//' || true; }
if diff <(hdr job.sh) <(hdr array.sh); then echo "headers in sync"; else echo "HEADERS DIFFER (above)" >&2; exit 1; fi
