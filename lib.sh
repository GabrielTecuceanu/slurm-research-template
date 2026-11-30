# Shared helpers for exp/*.sh drivers. Source it:  . "$(dirname "${BASH_SOURCE[0]}")/../lib.sh"
# Does not set shell options: env.sh sets them in the job's shell, but `bash exp/x.sh` is a child shell and does
# NOT inherit them. Every driver must start with `set -euo pipefail` BEFORE sourcing this file.

die ()   { echo "$*" >&2; exit 1; }
need ()  { [ -s "$1" ] || die "MISSING or EMPTY: $1"; }          # -s, not -f: a quota kill leaves 0-byte files
usage () { die "usage: $(basename "$0") $*"; }

# knob NAME DEFAULT -> export NAME (from the environment, else DEFAULT); refuse names that collide with system or
# tool variables; log where the value came from. `TEMP` once arrived as /tmp and the identity became `T/tmp`.
#   knob TEMPERATURE 0
knob () {
  local n=$1 d=$2
  case "$n" in
    TEMP|TMP|TMPDIR|HOME|USER|PATH|LANG|SHELL|PWD|HOSTNAME|TERM|SLURM_*|CUDA_*|HF_*|TORCH_*|VLLM_*|PYTHON*|OMP_*)
      die "knob name '$n' collides with a system/tool variable: rename it" ;;
  esac
  if [ -n "${!n+x}" ]; then
    echo "knob $n=${!n} (env)"
  else
    printf -v "$n" '%s' "$d"
    echo "knob $n=$d (default)"
  fi
  export "$n"
}

# banked FILE [KEY] -> true if FILE exists, is non-empty, and (optionally) contains the marker string KEY as a
# whole token (so '"iters": 3000' does not match '"iters": 30000').
#   banked results/run.json '"iters": 3000'    # "the file exists" is not "the file is current"
banked () {
  local f=$1 key=${2:-} esc
  [ -s "$f" ] || return 1
  [ -z "$key" ] && return 0
  esc=$(printf '%s' "$key" | sed 's/[][\.*^$()+?{}|\/]/\\&/g')
  grep -Eq -- "${esc}([^0-9A-Za-z.]|\$)" "$f"
}

# expect_identity IDENT -> echo the resolved identity as the first log line and enforce EXPECT=<substring>.
# An env var that never arrives gives a clean, correct, useless run; this is the positive guard.
# Also refuses identities over 200 characters: with sidecar suffixes (.judged.meta.json) longer names approach the
# 255-byte filename limit, and the error would only appear at write time, after hours of compute.
expect_identity () {
  local ident=${1:-}
  echo "identity: ${ident:-<all defaults: baseline configuration>}"
  (( ${#ident} <= 200 )) || die "identity too long (${#ident} > 200): use short knob codes"
  if [ -n "${EXPECT:-}" ] && [[ "$ident" != *"$EXPECT"* ]]; then
    die "EXPECT='$EXPECT' not in identity '$ident' (did an env var fail to arrive?)"
  fi
}

# step NAME OUTPUT_FILE [--key KEY] CMD... -> run CMD unless OUTPUT_FILE is banked (and current, if --key given).
#   The guard must test the artefact the NEXT step consumes (checkpoint, not just predictions).
step () {
  local name=$1 out=$2 key=; shift 2
  if [ "${1:-}" = "--key" ]; then key=$2; shift 2; fi
  if banked "$out" "$key"; then echo "=== $name: banked, skipping ($out) ==="; return 0; fi
  echo "=== $name ==="
  "$@"
  need "$out"
}
