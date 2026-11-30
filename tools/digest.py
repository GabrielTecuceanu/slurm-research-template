#!/usr/bin/env python3
"""One short digest per job group: job state, anomalies, and the result table. Read this instead of logs.

    python tools/digest.py NAME --jobs 123 124 \
        --bases BASE1 BASE2 [--seeds 0 1 2] --metrics asr,orr [--pct asr,orr] [--sacct results/digests/NAME.sacct]

Logs are slurm/logs/<job-name>-<jobid>.out, found by job id (a job id is unique, so this is not a sibling-glob).
--sacct is the output of `sacct -n -P -j IDS -o JobID,JobName,State,Elapsed,ExitCode` saved by /next-exp.
Result rows reuse tools/table.py (greedy CI cells, seed mean ± sd, MISSING seeds). Writes results/digests/NAME.txt
(and prints it). Exit code 1 if any job failed, any result is MISSING, or parse_error_rate is over 1%."""
import argparse
import glob
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
import parse_log  # noqa: E402
import table  # noqa: E402

MAX_ANOM = 5


def sacct_states(path):
    out = {}
    if path and Path(path).exists():
        for line in Path(path).read_text().splitlines():
            f = line.split("|")
            if len(f) >= 5 and f[0].isdigit():                      # job lines only, not .batch / .extern steps
                out[f[0]] = (f[1], f[2], f[3], f[4])
    return out


def log_for(job, logs_dir):
    hits = sorted(glob.glob(str(logs_dir / f"*-{job}.out")) + glob.glob(str(logs_dir / f"*-{job}_*.out")))
    return hits


def job_report(job, logs_dir, sacct):
    lines = []
    name, state, elapsed, exitcode = sacct.get(job, (None, None, None, None))
    logs = log_for(job, logs_dir)
    ok = True
    if state is not None:
        ok = state.startswith("COMPLETED")
        lines.append(f"job {job} {name}: {state} {elapsed} exit={exitcode}")
    elif not logs:
        lines.append(f"job {job}: NO sacct info and NO log found")
        return lines, False
    for lg in logs:
        text = Path(lg).read_text(errors="replace").splitlines()
        ended = any(l.startswith("end=") for l in text[-3:])
        ident = next((l[len("identity: "):] for l in text if l.startswith("identity: ")), "?")
        hits = [(i + 1, l) for i, l in enumerate(text) if parse_log.PATTERNS.search(l)]
        if state is None:
            ok = ok and ended and not any("Traceback" in l for l in text)
            lines.append(f"job {job} ({Path(lg).name}): {'reached end=' if ended else 'NO end= marker'}")
        lines.append(f"  identity: {ident[:150]}")
        lines.append(f"  anomaly lines: {len(hits)}")
        for i, l in hits[:MAX_ANOM]:
            lines.append(f"    L{i}: {l[:140]}")
    return lines, ok


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--jobs", nargs="*", default=[])
    ap.add_argument("--bases", nargs="*", default=[])
    ap.add_argument("--seeds", type=int, nargs="*", default=None)
    ap.add_argument("--metrics", default="")
    ap.add_argument("--pct", default="")
    ap.add_argument("--sacct", default=None)
    ap.add_argument("--root", default=str(common.ROOT))
    a = ap.parse_args(argv)
    root = Path(a.root)
    sacct = sacct_states(a.sacct)
    out, healthy = [f"# digest {a.name}", "", "## jobs"], True
    for job in a.jobs:
        lines, ok = job_report(job, root / "slurm/logs", sacct)
        out += lines
        healthy &= ok
    if a.bases and a.metrics:
        metrics = a.metrics.split(",")
        pct = set(filter(None, a.pct.split(",")))
        out += ["", "## results", "| run | " + " | ".join(metrics) + " |"]
        for base in a.bases:
            cells, used = table.row(base, metrics, a.seeds or None, pct, True, root / "results")
            out.append(f"| {base} | " + " | ".join(cells) + " |")
            if any("MISSING" in c for c in cells):
                healthy = False
            for name, c in zip(metrics, cells):
                m = re.match(r"([\d,.]+)", c)
                if name == "parse_error_rate" and m and float(m.group(1).replace(",", ".")) > (1.0 if name in pct else 0.01):
                    out.append(f"  WARN parse_error_rate over 1% in {base}: this run must not enter a table")
                    healthy = False
    out += ["", f"## verdict: {'OK' if healthy else 'PROBLEM (see above)'}", ""]
    text = "\n".join(out)
    common.atomic_write(root / "results/digests" / f"{a.name}.txt", text)
    print(text)
    return 0 if healthy else 1


if __name__ == "__main__":
    sys.exit(main())
