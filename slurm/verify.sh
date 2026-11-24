#!/bin/bash
# Environment smoke test. Submit it, do not srun it (a srun leaves no artefact):
#   sbatch -J verify --time=00:05:00 slurm/job.sh bash slurm/verify.sh
# torch.cuda.is_available() is NOT a sufficient check: it returns True on a card the wheel has no kernels for.
# A matmul forces a real kernel launch.
set -euo pipefail
nvidia-smi --query-gpu=name,compute_cap,driver_version --format=csv,noheader
python - <<'EOF'
import torch
print("torch", torch.__version__, "cuda", torch.version.cuda, "arch list", torch.cuda.get_arch_list())
x = torch.randn(8, 8, device="cuda")
print("kernel ok:", (x @ x).sum().item())
EOF
echo "verify OK"
