# CLAUDE.md

Research project run on a SLURM cluster. Each rule below exists because something broke in a previous project.
Cluster pitfalls and their fixes: `docs/CLUSTER_PITFALLS.md` (read it when a job fails).

## 0. Project facts (fill in once, then delete this line)

- Cluster login node: `<HOST>`; repo path: `<PATH>`; data path: `<PATH>` (sibling of the repo, never inside it)
- Account / partition / GPU: `<ACCOUNT>` / `<PARTITION>` / `<GPU, compute capability>`; max walltime `<HH:MM:SS>`
- Job slots at once: `<N>`; home quota: `<N GB>`; node-local scratch: `<e.g. /tmp, wiped at job end>`
- Known-bad nodes: `<list>` (kept in the `--exclude` line of **both** `slurm/job.sh` and `slurm/array.sh`, with the reason; `bash slurm/check_sync.sh` verifies the headers match)
- Queue mode only (§1): ssh alias `<HOST>`, cluster user `<USER>`, repo path on the cluster `<REPO>`, max jobs at once `<N>`
- Repo mounted on my laptop (sshfs etc.)? `<yes/no>`. If yes: the mount is live cluster state, slow per file,
  and anything written lands on the cluster.

## 1. The loop

```
Claude writes script/tool -> user runs: sbatch -J name slurm/job.sh <cmd> -> job writes results/ + slurm/logs/
  -> Claude reads results/ and logs from disk -> analysis goes to docs/ -> next experiment
```

- **Claude never submits jobs.** Write the script, hand over the exact `sbatch` line (`-J`, `--time`, `--array`,
  env vars). The user decides what occupies the job slots. (Optional exception: queue mode, below.)
- **Nothing runs directly on the login node**, CPU-only work included. Everything is `sbatch slurm/job.sh <cmd>`.
  Allowed on the login node: `pip`, `sbatch`, `squeue`, `sacct`, `scancel`. No interactive `srun` for checks
  (blocks, dies with the SSH session, leaves no artefact).
- **Claude never commits or stages unprompted.** Write files, report the diff.
- When the user says a job finished, look at `slurm/logs/` and `results/` instead of asking for a paste.
- Facts one cluster command answers exactly (quota, `sinfo`, GPU state, package versions, `du`): hand the user
  the command and wait. Do not reconstruct them by walking the filesystem; over a network mount `du` is slow and wrong.
- No wide `grep -r` / `find` / `du` on a mounted cluster path. Target exact files.
- **Queue mode (optional).** Planned jobs go in `docs/QUEUE.md` (one row each; `tools/queue_view.py` or `/queue` shows it next to `squeue`).
  `/next-exp` then submits the first eligible row over `ssh <HOST>` (smoke before real, at most `<N>` jobs at once, `--time`
  within MaxWall, never `scancel`), waits in the background, runs `tools/digest.py`, reads only the digest and updates the docs.
  To enable it: fill the queue-mode line in §0, set `CLUSTER_SSH`/`CLUSTER_USER` (or edit `tools/queue_view.py`), and remove
  `Bash(ssh * sbatch:*)` from `deny` in `.claude/settings.json` (a deny blocks even the permission prompt; leave it out of
  `allow` so each submit still asks). `/sync-docs` and `/handoff` bring STATUS/QUEUE/HANDOFF in line with disk before a `/clear`.
  Without queue mode nothing changes: Claude hands over the `sbatch` line.
- A direction is closed by a measurement on our data, never by a paper or an argument. A paper is a citation
  obligation and sets an expectation; keep the item open and write the cheap test.

## 2. Layout (identical across projects)

```
slurm/env.sh job.sh array.sh setup.sh verify.sh   job infrastructure; logs in slurm/logs/ (gitignored)
lib.sh                 bash helpers for drivers (die, need, usage, banked, step, expect_identity, knob); drivers start with `set -euo pipefail`
exp/<name>.sh          one thin driver per experiment; calls tools/
tools/*.py             one tool per step; import common.py; anchor paths on __file__ (digest.py, queue_view.py, parse_log.py and table.py come with the template)
tests/                 pytest, CPU only (`FAKE_LLM=1`: `common.fake_llm()` replaces any model call); run before handing over a script
results/               the RECORD: small json/csv/png + <identity>.meta.json sidecar per run
checkpoints/           a CACHE, not a record (gitignored)
docs/                  QUEUE.md (queue mode), EXX_PLAN.md (before running), EXX_RESULTS.md (after), STATUS.md, HANDOFF.md,
                       notes/<name>.md (per-block working memory, from notes/_TEMPLATE.md; used by /next-exp, /smoke)
```

- No absolute paths in code. Python: `common.ROOT`. Bash: `$SLURM_SUBMIT_DIR` / `${BASH_SOURCE[0]}`. SLURM copies
  batch scripts to a spool dir, so `$(dirname "$0")` in a submitted script does not point at the repo. Submit from the repo root.
- One dataset/config module. No second place that knows where data lives.

## 3. Job scripts

- **One entry point: `slurm/job.sh`**, parameterised by command and env vars. Do not create per-experiment
  wrappers (`slurm/ablation3.sh`, `slurm/night.sh`); they drift. Experiment logic lives in `exp/<name>.sh`:
  `sbatch -J x slurm/job.sh bash exp/x.sh`.
- sbatch CLI options override `#SBATCH` lines (`--time=00:10:00` for smoke runs). An `--exclude` on the CLI
  *replaces* the one in the header; re-list known-bad nodes.
- CPU-only jobs must lower the whole request: `-p <cpu-partition> --gres=NONE --cpus-per-task=1 --mem=8G`.
- Arrays: one job per seed, `sbatch --array=0-5 slurm/array.sh bash exp/x.sh seeds` (never `--array` with `job.sh`).
  `SEEDS` is the array index; a `SEEDS` on the submit line is ignored. Logs: `slurm/logs/<name>-<arrayjob>_<task>.out`.
- Env vars go on the submit line (`ITERS=3000 sbatch -J x slurm/job.sh ...`).
- Never edit a script a running job is executing (bash reads by byte offset; the job resumes mid-word).
- Check which account has which `MaxWall` before submitting; a short-wall account kills training at the limit.

## 4. Experiment scripts

1. **Smoke before scale.** Every new arm runs once tiny (200 iters / 1 seed / small subset, `--time=00:10:00`)
   before the N-seed submission. Hand over both lines.
2. **Idempotent.** Skip a step only if its output is present, non-empty and current: `[ -s file ]`, never `[ -f ]`
   (a quota kill leaves 0-byte files). "Current" means it carries the expected config keys, not merely that it exists.
3. **A guard must test the artefact the next step consumes.** If step B needs the checkpoint, skipping A because
   its predictions exist is a bug waiting for the first use that needs the checkpoint.
4. **Identity is derived, never matched.** The filename encodes the full config (`model__data__<every knob>__s<seed>`), built by one function; locate results by constructing the path and testing existence.
   Never `glob` for a result: every new axis silently widens old globs. A default is not an identity: a knob that
   changes behaviour goes in the name and the sidecar even at its default. Shortened names (`name[:60]`) make
   paths unpredictable; ask the function that shortens.
5. **Diagnostics that train or evaluate are not read-only.** A smoke/determinism run writes to a different
   identity (`smoke`, `iters` in the name). Write `X.tmp` then `mv` (atomic, `common.atomic_write`). Bank the
   old file (`__prebak`) before any intentional overwrite.
6. **Positive guards for env vars.** A missing env var yields a clean, correct, useless run. Every driver echoes
   its resolved identity as the first log line and honours `EXPECT=<substring>` (refuse to start otherwise);
   `lib.sh:expect_identity` does this. Print `<all defaults: baseline>` when nothing is overridden.
7. **Sidecar for every result:** `<identity>.meta.json` with args, git hash + dirty flag, seed, node, GPU,
   library versions, wall time, timestamps (`common.write_meta`). Old provenance paths are history; never rewrite them.
8. **Seeds explicit and in the identity.** Seed every RNG and dataloader worker. Determinism is a flag (`det=1`),
   off by default so runs stay comparable with banked ones; do not claim bit-exactness. Measure the run-to-run
   noise floor once (same inputs, two runs) and quote deltas against it.
9. **Compare like with like.** Same split, same example population, same seeds, same metric definition; pair by
   (config, seed). Never select on the evaluation split. ≤3 seeds is a screen, not a result; report n with mean ± sd.
10. **Fail loud:** `set -euo pipefail` at the top of every driver (a child `bash exp/x.sh` does not inherit the job
    shell's options), `die`/`need`, no `|| true` unless documented.
11. **Knobs through `knob NAME DEFAULT`** (`lib.sh`), never `${NAME:-default}` by hand: it logs where each value came from and refuses names that
    collide with system or tool variables (`TEMP`, `TMP`, `HOME`, `PATH`, `SLURM_*`, `CUDA_*`, `HF_*`...; `TEMP` once arrived as `/tmp` and the
    identity became `T/tmp`). `expect_identity` also refuses identities over 200 characters (sidecar suffixes hit the 255-byte filename limit at write time, after the compute).
12. **Pin what you download.** Models load at the commit in `models.lock` (`common.model_revision`, `python tools/common.py pin <repo>`), model and tokenizer
    both; never `main` (chat templates change). Caches live in scratch (`slurm/env.sh`), never in home.
13. **Checkpoints are a cache; results are the record.** Keep a `PROTECTED` pattern for the checkpoints behind the
    reported model and change it in the same commit as the reported model. Never prune a checkpoint with no prediction file.

## 5. Writing results

- Machine-readable first: `results/<identity>.json` = `{"config": {...}, "metrics": {...}}` (+ `<identity>.meta.json`); summaries read only `metrics`, so a new knob needs
  no code change. Logs are for debugging, JSON is the record. Never commit raw generations or other sensitive text; keep them in a gitignored `results/preds/`.
- Every driver has a `summary` mode that re-reads banked files (free, no GPU) and prints one table: constructed
  paths, `n` column, `nan` for missing cells (never silently dropped rows), units in headers, no width-truncating f-strings.
- `docs/EXX_PLAN.md` is written **before** the run (hypothesis, arms, seeds, pass/fail threshold, what each outcome
  means). Thresholds are not moved after seeing results. Wrong earlier readings are corrected in place and marked.
- `docs/STATUS.md`: where the project is and what is next; summarises nothing a results file records (point to it).
  `docs/HANDOFF.md`: what is in flight, reference numbers, traps; for resuming a cleared session.
- Edits to critical docs: write temp, flush + fsync, compare size, then `os.replace`. A full quota truncates
  `open(p,"w").write()` to 0 bytes without an error.

## 6. Reading results and logs (analysis protocol)

0. Read the digest first: `python tools/digest.py <name> --jobs <ids> --bases <identities> --metrics <m,...>` writes `results/digests/<name>.txt` (job state, anomalies,
   result table, MISSING cells). It replaces reading logs; open one raw log only if it shows a failure, through `python tools/parse_log.py <log>`.
1. What finished: `ls -t results/ | head`; `sacct -j <id> --format=JobID,State,ExitCode,Elapsed,MaxRSS`
   (ask the user to run it if you have no cluster shell); `slurm/logs/<name>-<id>.out`.
2. Read the **first** log lines before any number: resolved identity, git stamp, node, GPU line.
3. Read the **last** lines: clean end vs traceback. A log that ends cleanly at the last step with no result file,
   or a 0-byte result, is the signature of a **disk-quota kill**. First check: `du -sh ~` / the quota command, run on the cluster.
4. Compare the sidecar to the intended args (iters, seed, flags). A smoke result in a table of full runs inflates sd.
5. "We don't have X" / "X is unrun" is a claim about now: re-run the `ls` before saying it.
6. State findings with n, mean ± sd, the noise floor and the paired delta. Say what a result does not show.
   Keep "measured" and "inferred" apart.
7. A free/offline check can refute a premise only against a threshold declared before it ran. It never prices an
   arm; a positive screen earns a GPU run. If compute is cheap relative to the question, run it.

## 7. Hygiene

- Secrets only in `.env` (gitignored, see `.env.example`), sourced by `env.sh`. Model/pip caches outside the repo.
- Gitignored: `slurm/logs/`, `checkpoints/`, `.venv*`, large `results/preds/`. Tracked: small result JSONs and all `.meta.json`.
- Two incompatible dependency stacks get two venvs (`VENV=.venv-x` at submit); pins in `requirements/`.
- After a cluster/provider move: run the recorded regression experiment first and require it to reproduce its number.
