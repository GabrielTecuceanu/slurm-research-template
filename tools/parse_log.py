#!/usr/bin/env python3
"""Compact view of a SLURM log so nobody (human or Claude) has to read the whole file.
    python tools/parse_log.py slurm/logs/<name>-<id>.out [--tail 25]
Prints: header (identity/git/node/GPU), anomaly lines with line numbers, last N lines, and a verdict hint."""
import argparse
import re
import sys

PATTERNS = re.compile(
    r"Traceback|Error|ERROR|Exception|NO VISIBLE GPU|CUDA error|CUDA out of memory|out of memory|OOM|Killed|"
    r"No space|ENOSPC|MISSING|EXPECT=|DUE TO TIME LIMIT|CANCELLED|\bnan\b|\bNaN\b|no kernel image|"
    r"NCCL|knob .* collides"
)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--tail", type=int, default=25)
    ap.add_argument("--max-hits", type=int, default=30)
    a = ap.parse_args()
    lines = open(a.log, errors="replace").read().splitlines()
    print(f"# {a.log}: {len(lines)} lines")
    print("## header")
    for l in lines[:8]:
        print("  ", l[:200])
    hits = [(i + 1, l) for i, l in enumerate(lines) if PATTERNS.search(l)]
    print(f"## anomaly lines: {len(hits)} (showing first {a.max_hits})")
    for i, l in hits[: a.max_hits]:
        print(f"  L{i}: {l[:200]}")
    print(f"## last {a.tail} lines")
    for l in lines[-a.tail:]:
        print("  ", l[:200])
    ended = any(l.startswith("end=") for l in lines[-3:])
    traceback = any("Traceback" in l for l in lines)
    print("## hint:", "reached end= marker" if ended else "NO end= marker (killed, timed out, still running, or quota kill)",
          "| traceback present" if traceback else "| no traceback")


if __name__ == "__main__":
    sys.exit(main())
