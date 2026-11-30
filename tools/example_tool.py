#!/usr/bin/env python3
"""Example tool: replace the body of run() with real work. Keep the shape:
args in -> result JSON ({"config": ..., "metrics": ...}) + .meta.json sidecar out, written atomically."""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402


def run(seed, iters, lr, det):
    common.seed_everything(seed, det=bool(det))
    # ... training / evaluation goes here ...
    return {"metric": 0.0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--iters", type=int, default=3000)
    ap.add_argument("--lr", type=float, default=0.01)
    ap.add_argument("--det", type=int, default=0, choices=[0, 1])   # deterministic kernels; off = comparable with banked runs
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    t0 = time.time()
    metrics = run(a.seed, a.iters, a.lr, a.det)
    # config and metrics are separate keys: summarize.py reads only "metrics", so new knobs need no code change
    result = {"config": {"seed": a.seed, "iters": a.iters, "lr": a.lr, "det": a.det}, "metrics": metrics}
    common.atomic_write(a.out, json.dumps(result, indent=2))
    common.write_meta(a.out, vars(a), wall_s=round(time.time() - t0, 1))
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
