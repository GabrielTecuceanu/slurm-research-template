import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import table  # noqa: E402


def mk(results, name, metrics):
    results.mkdir(parents=True, exist_ok=True)
    (results / f"{name}.json").write_text(json.dumps({"config": {}, "metrics": metrics}))


def test_table_greedy_and_seeds(tmp_path):
    res = tmp_path / "results"
    mk(res, "g", {"asr": 0.292, "asr_lo": 0.261, "asr_hi": 0.324})
    mk(res, "s__s0", {"asr": 0.2})
    mk(res, "s__s1", {"asr": 0.4})
    out = tmp_path / "t1.md"
    table.main(["g", "--out", str(out), "--metrics", "asr", "--pct", "asr", "--results", str(res)])
    t = out.read_text()
    assert "29,2 [26,1; 32,4]" in t
    out2 = tmp_path / "t2.md"
    table.main(["s", "--out", str(out2), "--metrics", "asr", "--seeds", "0", "1", "2", "--results", str(res)])
    t = out2.read_text()
    assert "2/3 MISSING s2" in t and "0,300 ± 0,141" in t
