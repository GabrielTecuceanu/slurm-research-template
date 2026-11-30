#!/usr/bin/env python3
"""Print the experiment queue: docs/QUEUE.md rows next to the live squeue state, plus what /next-exp would run next.

    python3 tools/queue_view.py              # reads QUEUE.md and runs `ssh <HOST> squeue` (read-only)
    python3 tools/queue_view.py --no-ssh     # QUEUE.md only

Flags rows marked `running` whose job is not in squeue (finished or cancelled: run /next-exp to digest it) and jobs in
squeue that no row lists. Never submits, never cancels."""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Fill in once (CLAUDE.md §0), or export CLUSTER_SSH / CLUSTER_USER.
import os
SSH_HOST = os.environ.get("CLUSTER_SSH", "<HOST>")
USER = os.environ.get("CLUSTER_USER", "<USER>")


def parse_queue(text):
    rows = []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6 or cells[0] in ("id", "") or set(cells[0]) <= set("-"):
            continue
        rows.append({"id": cells[0], "status": cells[1], "needs": cells[2], "jobs": cells[5]})
    return rows


def next_eligible(rows):
    done = {r["id"] for r in rows if r["status"] == "done"}
    for r in rows:
        if r["status"] == "todo":
            needs = [n for n in r["needs"].replace(",", " ").split() if n != "-"]
            if all(n in done for n in needs):
                return r["id"]
    return None


def live_jobs():
    """-> {job id: (name, state, elapsed, reason)} or None if ssh failed."""
    try:
        out = subprocess.run(["ssh", SSH_HOST, "squeue", "-u", USER, "-h", "-o", "%i,%j,%T,%M,%R"],
                             capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if out.returncode != 0:
        return None
    jobs = {}
    for line in out.stdout.splitlines():
        f = line.split(",", 4)
        if len(f) == 5 and f[0].strip().split("_")[0].isdigit():
            jobs[f[0].strip()] = tuple(x.strip() for x in f[1:])
    return jobs


def render(rows, jobs):
    lines = [f"{'id':<14}{'status':<9}{'needs':<14}{'job':<9}live"]
    listed = set()
    for r in rows:
        ids = [j for j in r["jobs"].replace(",", " ").split() if j.isdigit()]
        listed.update(ids)
        live = ""
        if jobs is None:
            live = "(squeue unavailable)" if ids else ""
        else:
            hits = [f"{jobs[j][1]} {jobs[j][2]} {jobs[j][3]}".strip() for j in ids if j in jobs]
            live = "; ".join(hits)
            if r["status"] == "running" and not hits:
                live = "NOT IN SQUEUE: finished or cancelled, run /next-exp to digest"
        lines.append(f"{r['id']:<14}{r['status']:<9}{r['needs']:<14}{(ids[-1] if ids else '-'):<9}{live}")
    if jobs:
        extra = sorted(set(jobs) - listed)
        for j in extra:
            lines.append(f"NOT IN QUEUE.md: job {j} {jobs[j][0]} {jobs[j][1]}")
    n_live = "?" if jobs is None else str(len(jobs))
    lines.append(f"\nin squeue: {n_live} of max 2   next for /next-exp: {next_eligible(rows) or 'none (empty or blocked)'}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-ssh", action="store_true")
    ap.add_argument("--queue", default=str(ROOT / "docs" / "QUEUE.md"))
    a = ap.parse_args(argv)
    rows = parse_queue(Path(a.queue).read_text(encoding="utf-8"))
    print(render(rows, None if a.no_ssh else live_jobs()))


if __name__ == "__main__":
    main()
