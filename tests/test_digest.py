import json

import digest


def setup(tmp_path):
    (tmp_path / "slurm/logs").mkdir(parents=True)
    (tmp_path / "results").mkdir()
    (tmp_path / "slurm/logs/ex-11.out").write_text("identity: ex__a\nstuff\nend=2026\n")
    (tmp_path / "slurm/logs/ex-12.out").write_text("identity: ex__b\nTraceback (most recent call last)\n")
    (tmp_path / "results/ex__a.json").write_text(json.dumps({"config": {}, "metrics": {"asr": 0.5}}))


def test_ok_and_problem(tmp_path, capsys):
    setup(tmp_path)
    rc = digest.main(["good", "--jobs", "11", "--bases", "ex__a", "--metrics", "asr", "--root", str(tmp_path)])
    assert rc == 0 and "verdict: OK" in capsys.readouterr().out
    assert (tmp_path / "results/digests/good.txt").exists()
    rc = digest.main(["bad", "--jobs", "11", "12", "--bases", "ex__a", "ex__missing", "--metrics", "asr",
                      "--root", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 1 and "NO end= marker" in out and "MISSING" in out and "PROBLEM" in out


def test_sacct_state_wins(tmp_path, capsys):
    setup(tmp_path)
    sa = tmp_path / "s.sacct"
    sa.write_text("11|ex|TIMEOUT|12:00:00|0:0\n11.batch|batch|CANCELLED|12:00:00|0:15\n")
    rc = digest.main(["t", "--jobs", "11", "--sacct", str(sa), "--root", str(tmp_path)])
    assert rc == 1 and "TIMEOUT" in capsys.readouterr().out
