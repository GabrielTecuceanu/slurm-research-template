"""Shared helpers. Every tool imports this and anchors paths on ROOT, never on the cwd or an absolute path."""
import importlib.metadata as md
import json
import os
import platform
import random
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
_T0 = time.time()


def data_dir():
    """The data location is defined in ONE place, slurm/env.sh (DATA_DIR). Tools run via slurm/job.sh, so it is set."""
    if "DATA_DIR" not in os.environ:
        raise RuntimeError("DATA_DIR not set: run through slurm/job.sh (slurm/env.sh defines it)")
    return Path(os.environ["DATA_DIR"])


def atomic_write(path, text):
    """Write to a temp file, flush+fsync, verify the size, then rename. A full quota otherwise leaves a 0-byte file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    data = text.encode() if isinstance(text, str) else text
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    if tmp.stat().st_size != len(data):
        tmp.unlink(missing_ok=True)
        raise OSError(f"short write to {path}: refusing to replace it (quota full?)")
    os.replace(tmp, path)


def _git():
    """commit/dirty are None (unknown), not False, when git is unavailable. Dirty ignores results/ (our own output)."""
    def run(*a):
        try:
            return subprocess.check_output(["git", "-C", str(ROOT), *a], text=True, stderr=subprocess.DEVNULL).strip()
        except Exception:
            return None
    st = run("status", "--porcelain", "--", ".", ":(exclude)results")
    return {"commit": run("rev-parse", "--short", "HEAD"),
            "dirty": None if st is None else bool(st),
            "dirty_files": None if st is None else len(st.splitlines())}


def _versions(pkgs=("numpy", "torch", "scipy", "pandas", "transformers")):
    out = {}
    for p in pkgs:
        try:
            out[p] = md.version(p)
        except md.PackageNotFoundError:
            pass
    return out


def write_meta(result_path, args, **extra):
    """Sidecar <result>.meta.json: everything needed to know what produced the result."""
    meta = {
        "result": Path(result_path).name,
        "args": args,
        "git": _git(),
        "host": socket.gethostname(),
        "slurm_job": os.environ.get("SLURM_JOB_ID"),
        "python": platform.python_version(),
        "argv": sys.argv,
        "libs": _versions(),
        "started": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(_T0)),
        "finished": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "wall_s": round(time.time() - _T0, 1),
    }
    try:
        import torch
        meta["torch"] = torch.__version__
        meta["gpu"] = torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
    except ImportError:
        pass
    meta.update(extra)
    p = Path(result_path)
    atomic_write(p.with_suffix(".meta.json"), json.dumps(meta, indent=2, default=str))


def seed_everything(seed, det=False):
    """Seed every RNG. det=True additionally requests deterministic kernels; it is OFF by default so runs stay
    comparable with banked ones, and it is part of the identity (det0/det1). Do not claim bit-exactness."""
    random.seed(seed)
    try:
        import numpy as np
        np.random.seed(seed)
    except ImportError:
        pass
    try:
        import torch
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
        if det:
            torch.backends.cudnn.deterministic = True
            torch.backends.cudnn.benchmark = False
            torch.use_deterministic_algorithms(True, warn_only=True)
    except ImportError:
        pass


def worker_init_fn_for(seed):
    """DataLoader(worker_init_fn=common.worker_init_fn_for(seed)): seeds python/numpy RNGs in every worker."""
    def init(worker_id):
        random.seed(seed + worker_id)
        try:
            import numpy as np
            np.random.seed((seed + worker_id) % 2**32)
        except ImportError:
            pass
    return init
