#!/usr/bin/env bash
# Skeleton for an experiment driver. Copy to exp/<name>.sh.
#   sbatch -J smoke --time=00:10:00 slurm/job.sh bash exp/example.sh smoke      # always first
#   sbatch -J ex --array=0-5 slurm/array.sh bash exp/example.sh seeds           # one job per seed
#   sbatch -J ex slurm/job.sh bash exp/example.sh summary                       # re-read banked files, no GPU needed
# Knobs come from env vars; every knob that changes behaviour appears in the identity, even at its default.
set -euo pipefail    # a child `bash exp/x.sh` does NOT inherit the options env.sh set in the job shell
. "$(dirname "${BASH_SOURCE[0]}")/../lib.sh"
cd "$(dirname "${BASH_SOURCE[0]}")/.."

knob ITERS 3000
knob LR 0.01
knob DET 0        # deterministic kernels; part of the identity
SMOKE=""
SEED_LIST="${SEEDS:-0 1 2 3 4 5}"

# Identity = every knob that changes behaviour. Build it in ONE place; construct paths from it, never glob.
# Order: <tool>__<knobs...>__s<seed>. Smoke runs carry __smoke so they can never overwrite a real run.
ident () {  # ident SEED
  local id="example__iters${ITERS}__lr${LR}__det${DET}"
  [ -z "$SMOKE" ] || id="${id}__smoke"
  echo "${id}__s$1"
}

run_seed () {
  local seed=$1 id out
  id=$(ident "$seed")
  out="results/${id}.json"
  expect_identity "$id"
  banked "$out" "\"iters\": ${ITERS}" && { echo "banked: $out"; return; }
  python tools/example_tool.py --seed "$seed" --iters "$ITERS" --lr "$LR" --det "$DET" --out "$out"
  need "$out"
}

case "${1:-}" in
  smoke)   ITERS=200; SMOKE=1; SEED_LIST=0; run_seed 0 ;;
  seeds)   for s in $SEED_LIST; do run_seed "$s"; done ;;
  summary) expect_identity "$(ident "<seed>")" ;;
  *) usage "smoke|seeds|summary" ;;
esac

echo
echo "=== banked results ==="
paths=(); for s in $SEED_LIST; do paths+=("results/$(ident "$s").json"); done   # constructed, so a missing seed shows as MISSING/nan
python tools/summarize.py "${paths[@]}"
