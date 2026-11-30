#!/usr/bin/env python3
"""Build a markdown table from result files and record exactly which runs went into it.

    python tools/table.py --out docs/tables/e3.md --metrics asr,orr --pct asr,orr \
        --seeds 0 1 2  BASE_IDENTITY_1 BASE_IDENTITY_2 ...

Rows are identity BASES, constructed paths, never globs:
  without --seeds : results/<base>.json                      one greedy run; <m>_lo/<m>_hi -> "29,2 [26,1; 32,4]"
  with    --seeds : results/<base>__s<k>.json for each k     "mean ± sd", missing seeds -> "2/3 MISSING s2"
Result files are {"config": {...}, "metrics": {...}}."""
import argparse
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402


def load(path):
    try:
        if path.stat().st_size == 0:
            return None
        m = json.loads(path.read_text()).get("metrics")
        return m if isinstance(m, dict) else None
    except (OSError, ValueError):
        return None


def fmt(v, pct, comma):
    v = v * 100 if pct else v
    s = f"{v:.1f}" if pct else f"{v:.3f}"
    return s.replace(".", ",") if comma else s


def row(base, metrics, seeds, pct, comma, results):
    paths = [results / (f"{base}.json" if seeds is None else f"{base}__s{k}.json") for k in (seeds or [None])]
    loaded = [(p, load(p)) for p in paths]
    used = [p.name for p, m in loaded if m is not None]
    cells = []
    if seeds is None:
        m = loaded[0][1]
        for name in metrics:
            if m is None or name not in m:
                cells.append("MISSING")
                continue
            c = fmt(m[name], name in pct, comma)
            if f"{name}_lo" in m and f"{name}_hi" in m:
                c += f" [{fmt(m[f'{name}_lo'], name in pct, comma)}; {fmt(m[f'{name}_hi'], name in pct, comma)}]"
            cells.append(c)
    else:
        miss = [f"s{k}" for k, (_, m) in zip(seeds, loaded) if m is None]
        for name in metrics:
            vals = [m[name] for _, m in loaded if m is not None and name in m]
            if not vals:
                cells.append("MISSING")
                continue
            c = fmt(st.mean(vals), name in pct, comma)
            if len(vals) > 1:
                c += " ± " + fmt(st.stdev(vals), name in pct, comma)
            if miss:
                c += f" ({len(vals)}/{len(seeds)} MISSING {' '.join(miss)})"
            cells.append(c)
    return cells, used


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("bases", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--metrics", required=True, help="comma-separated metric names (columns)")
    ap.add_argument("--pct", default="", help="comma-separated metrics shown x100")
    ap.add_argument("--seeds", type=int, nargs="*", default=None)
    ap.add_argument("--caption", default="")
    ap.add_argument("--dot", action="store_true", help="decimal point instead of comma")
    ap.add_argument("--results", default=str(common.RESULTS))
    a = ap.parse_args(argv)
    metrics = a.metrics.split(",")
    pct = set(filter(None, a.pct.split(",")))
    seeds = a.seeds or None
    lines = []
    if a.caption:
        lines += [a.caption, ""]
    lines += ["| run | " + " | ".join(metrics) + " |", "|---|" + "---|" * len(metrics)]
    included = []
    for base in a.bases:
        cells, used = row(base, metrics, seeds, pct, not a.dot, Path(a.results))
        included += used
        lines.append(f"| {base} | " + " | ".join(cells) + " |")
    if seeds:
        lines += ["", f"mean ± sd (ddof=1) over seeds {' '.join(map(str, seeds))}; n = prompts per run, see result files."]
    lines.append("")
    common.atomic_write(a.out, "\n".join(lines))
    print(f"wrote {a.out} ({len(included)} result files)")


if __name__ == "__main__":
    main()
