#!/usr/bin/env python3
"""Summarise result files. Arguments are CONSTRUCTED paths (preferred) and/or globs, relative to the repo root:
    python tools/summarize.py results/example__iters3000__lr0.01__det0__s0.json results/example__...__s1.json
    python tools/summarize.py 'results/example__iters3000__lr0.01__det0__s*.json'     # a glob = a family summary only
A path (no glob characters) that is missing or empty is reported as MISSING and counts as nan: never silently dropped.
Result files are {"config": {...}, "metrics": {...}}; only "metrics" (numeric values) is summarised.
Prints n (of expected), mean +- sd per metric."""
import glob
import json
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(arg):
    """-> list of (path, dict-or-None). None = missing/empty/unreadable."""
    if any(c in arg for c in "*?["):
        return [(f, _read(f)) for f in sorted(glob.glob(str(ROOT / arg))) if not f.endswith(".meta.json")]
    return [(str(ROOT / arg), _read(ROOT / arg))]


def _read(p):
    try:
        return json.load(open(p)) if Path(p).stat().st_size > 0 else None
    except (OSError, ValueError):
        return None


def _metrics(r):
    m = r.get("metrics") if isinstance(r, dict) else None
    return m if isinstance(m, dict) else None


def main(args):
    items = [it for a in args for it in load(a)]
    if not items:
        print("no results and no paths given:", args)
        return
    rows = [r for _, r in items]
    missing = [Path(p).name for p, r in items if r is None]
    present = [r for r in rows if r is not None]
    print(f"n_expected={len(rows)} n_present={len(present)} n_missing={len(missing)}")
    for m in missing:
        print(f"  MISSING: {m}")
    rows = [None if r is None else _metrics(r) for r in rows]
    present = [r for r in rows if r is not None]
    metrics = sorted({k for r in present for k, v in r.items() if isinstance(v, (int, float)) and not isinstance(v, bool)})
    print(f"  {'metric':<28} {'n':>7} {'mean':>10} {'sd':>10}")
    for m in metrics:
        vals = [r.get(m, float("nan")) if r is not None else float("nan") for r in rows]
        good = [v for v in vals if v == v]
        mean = st.mean(good) if good else float("nan")
        sd = st.stdev(good) if len(good) > 1 else float("nan")
        print(f"  {m:<28} {len(good):>3}/{len(rows):<3} {mean:>10.3f} {sd:>10.3f}")
    if not metrics:
        print("  (no numeric metrics found: every cell is nan)")


if __name__ == "__main__":
    main(sys.argv[1:] or ["results/*.json"])
