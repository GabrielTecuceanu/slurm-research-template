import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import queue_view as q

TABLE = """# Queue
| id | status | needs | sbatch | digest | job ids | notes |
|---|---|---|---|---|---|---|
| a | done | - | `sbatch -J a` | `a` | 11 | ok |
| b | running | a | `sbatch -J b` | `b` | 12 | x |
| c | todo | b | `sbatch -J c` | `c` | | y |
| d | todo | a | `sbatch -J d` | `d` | | z |
"""


def test_parse_and_next():
    rows = q.parse_queue(TABLE)
    assert [r["id"] for r in rows] == ["a", "b", "c", "d"] and rows[1]["jobs"] == "12"
    assert q.next_eligible(rows) == "d"          # c waits for b


def test_render_flags():
    rows = q.parse_queue(TABLE)
    out = q.render(rows, {"99": ("other", "RUNNING", "0:10", "n1")})
    assert "NOT IN SQUEUE" in out and "NOT IN QUEUE.md: job 99" in out and "next for /next-exp: d" in out
    out = q.render(rows, {"12": ("b", "RUNNING", "1:00", "n1")})
    assert "RUNNING 1:00 n1" in out and "NOT IN SQUEUE" not in out
    assert "squeue unavailable" in q.render(rows, None)
