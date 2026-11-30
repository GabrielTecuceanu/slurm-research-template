"""lib.sh helpers, tested through bash. CPU only."""
import subprocess

import pytest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sh(script, env=None):
    return subprocess.run(["bash", "-c", f"set -euo pipefail; . {ROOT}/lib.sh; {script}"],
                          capture_output=True, text=True, env=env)


def test_knob_default_and_env():
    r = sh("knob TEMPERATURE 0; echo val=$TEMPERATURE", env={"PATH": "/usr/bin:/bin"})
    assert "knob TEMPERATURE=0 (default)" in r.stdout and "val=0" in r.stdout
    r = sh("knob TEMPERATURE 0; echo val=$TEMPERATURE", env={"PATH": "/usr/bin:/bin", "TEMPERATURE": "0.7"})
    assert "(env)" in r.stdout and "val=0.7" in r.stdout


def test_knob_refuses_reserved_names():
    for name in ("TEMP", "TMPDIR", "HOME", "HF_HOME", "CUDA_VISIBLE_DEVICES", "VLLM_X", "SLURM_JOB_ID"):
        r = sh(f"knob {name} 1")
        assert r.returncode != 0 and "collides" in r.stderr, name


def test_banked_whole_token(tmp_path):
    f = tmp_path / "r.json"
    f.write_text('{"iters": 30000}')
    assert sh(f"banked {f}").returncode == 0
    assert sh(f"banked {f} '\"iters\": 30000'").returncode == 0
    assert sh(f"banked {f} '\"iters\": 3000'").returncode != 0      # prefix must not match
    assert sh(f"banked {tmp_path}/missing.json").returncode != 0
    (tmp_path / "empty.json").write_text("")
    assert sh(f"banked {tmp_path}/empty.json").returncode != 0      # 0-byte file = not banked


def test_expect_identity():
    assert sh("expect_identity a__b").returncode == 0
    r = sh("EXPECT=zzz expect_identity a__b")
    assert r.returncode != 0 and "EXPECT" in r.stderr
    r = sh("expect_identity " + "x" * 201)
    assert r.returncode != 0 and "too long" in r.stderr
    assert sh("expect_identity " + "x" * 200).returncode == 0
