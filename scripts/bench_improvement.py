"""Re-measure the ModelRegistry caching optimisation (Phase-1 finish F2).

Optimisation under test (ai/registry.py): each model is loaded at most once per process and reused by every
later job. Without it, every job builds its own ModelRegistry, so all models are loaded again for each job
(this is what `run_pipeline_job(..., registry=None)` does).

Protocol
  * clip: FLEURS en_us validation (dev) clip fleurs_en_val_1548.wav, target hi, MMS-TTS, Module-1 + Module-2;
  * one run = a fresh Python process that serves TWO consecutive jobs on the same clip (a server receiving two uploads):
      off -> each job gets its own ModelRegistry (models loaded per job)
      on  -> both jobs share one ModelRegistry (models loaded once)
  * 3 runs per mode, interleaved off/on, seeds 0, 1, 2 (python/numpy/torch seeded; v1 TTS seed is fixed at 0 in app/worker.py);
  * recorded per run: wall time of job 1, job 2 and the whole process, peak RSS of the process, model load counts;
  * HF_HUB_OFFLINE=1 (local cache only). Storage goes to a temporary directory that is deleted afterwards.

Output: experiments/runs/<UTC>_improvement/{config.json, environment.json, runs.jsonl, metrics.json}

  .venv/bin/python scripts/bench_improvement.py
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import resource
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLIP = "datasets/derived/phase1_dev_wavs/fleurs_en_val_1548.wav"
LANG = "hi"
SEEDS = (0, 1, 2)
MODES = ("off", "on")


def worker(mode: str, seed: int) -> None:
    import random

    import numpy as np
    import torch

    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    sys.path.insert(0, str(ROOT))
    from ai.registry import ModelRegistry
    from app.db import init_db
    from app.worker import create_project_from_file, run_pipeline_job

    t_proc = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="omnicast_bench_") as td:
        storage = Path(td)
        init_db(storage)
        shared = ModelRegistry() if mode == "on" else None
        jobs, loads = [], []
        for j in range(2):
            t0 = time.perf_counter()
            reg = shared if shared is not None else ModelRegistry()
            p = create_project_from_file(ROOT / CLIP, LANG, storage_root=storage, project_id=f"bench_{mode}_{seed}_{j}")
            detail = run_pipeline_job(p["id"], registry=reg, storage_root=storage, enable_quality_repair=True)
            jobs.append(round(time.perf_counter() - t0, 3))
            loads.append(dict(reg.load_counts))
            assert detail["status"] == "COMPLETED", detail["status"]
            if shared is None:
                reg.close()
        if shared is not None:
            shared.close()
    print(json.dumps({"mode": mode, "seed": seed, "job_wall_s": jobs, "process_jobs_wall_s": round(time.perf_counter() - t_proc, 3),
                      "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20, 1),
                      "load_counts_after_each_job": loads}))


def _stats(xs: list[float]) -> dict:
    return {"median": round(statistics.median(xs), 3), "min": round(min(xs), 3), "max": round(max(xs), 3), "values": xs}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--worker", choices=MODES)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    if a.worker:
        worker(a.worker, a.seed)
        return 0

    sys.path.insert(0, str(ROOT))
    from importlib import metadata

    from experiments.runlog import PKGS, _git_tree
    rid = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + "_improvement"
    d = ROOT / "experiments/runs" / rid
    d.mkdir(parents=True, exist_ok=False)
    code = _git_tree()
    env_vars = {"HF_HUB_OFFLINE": "1", "TOKENIZERS_PARALLELISM": "false"}
    config = {"script": "scripts/bench_improvement.py", "optimisation": "ModelRegistry model caching (ai/registry.py)",
              "clip": CLIP, "split": "validation (dev)", "target_lang": LANG, "tts": "mms_tts", "quality_repair": True,
              "jobs_per_run": 2, "seeds": list(SEEDS), "order": [f"{m}:{s}" for s in SEEDS for m in MODES], "env": env_vars}
    (d / "config.json").write_text(json.dumps(config, indent=2))
    pk = {}
    for p in PKGS:
        try:
            pk[p] = metadata.version(p)
        except metadata.PackageNotFoundError:
            pk[p] = None
    (d / "environment.json").write_text(json.dumps({
        "run_id": rid, "started_utc": datetime.now(UTC).isoformat(timespec="seconds"), "python": sys.version,
        "platform": platform.platform(), "packages": pk, "code": code,
        "cpu": subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip(),
        "mem_bytes": int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout.strip() or 0)}, indent=2))
    runs = []
    for seed in SEEDS:
        for mode in MODES:
            cmd = [sys.executable, "scripts/bench_improvement.py", "--worker", mode, "--seed", str(seed)]
            t0 = time.perf_counter()
            proc = subprocess.run(cmd, cwd=ROOT, env={**os.environ, **env_vars}, capture_output=True, text=True)
            if proc.returncode != 0:
                (d / f"failed_{mode}_{seed}.log").write_text(proc.stdout + proc.stderr)
                raise SystemExit(f"[FAIL] {mode} seed {seed}: see {d / f'failed_{mode}_{seed}.log'}")
            rec = json.loads(proc.stdout.strip().splitlines()[-1])
            rec.update(command=" ".join(cmd[1:]), process_wall_s_incl_imports=round(time.perf_counter() - t0, 3))
            runs.append(rec)
            with (d / "runs.jsonl").open("a") as f:
                f.write(json.dumps(rec) + "\n")
            print(f"[RUN] {mode} seed={seed} jobs={rec['job_wall_s']} rss={rec['peak_rss_mb']} MB", flush=True)

    m: dict = {"run_id": rid, "commit": code.get("commit"), "worktree_tree_hash": code.get("worktree_tree_hash"),
               "commands": [r["command"] for r in runs], "label": "PILOT, dev split, not a result", "per_mode": {}}
    for mode in MODES:
        rs = [r for r in runs if r["mode"] == mode]
        m["per_mode"][mode] = {"job1_wall_s": _stats([r["job_wall_s"][0] for r in rs]), "job2_wall_s": _stats([r["job_wall_s"][1] for r in rs]),
                               "two_jobs_wall_s": _stats([r["process_jobs_wall_s"] for r in rs]), "peak_rss_mb": _stats([r["peak_rss_mb"] for r in rs]),
                               "model_loads_after_job2": rs[0]["load_counts_after_each_job"][1]}
    off, on = m["per_mode"]["off"], m["per_mode"]["on"]
    j2 = 100.0 * (off["job2_wall_s"]["median"] - on["job2_wall_s"]["median"]) / off["job2_wall_s"]["median"]
    tot = 100.0 * (off["two_jobs_wall_s"]["median"] - on["two_jobs_wall_s"]["median"]) / off["two_jobs_wall_s"]["median"]
    m["gain"] = {"job2_wall_reduction_pct": round(j2, 1), "two_jobs_wall_reduction_pct": round(tot, 1),
                 "job2_speedup_x": round(off["job2_wall_s"]["median"] / on["job2_wall_s"]["median"], 2),
                 "meets_10pct_threshold": j2 >= 10.0,
                 "definition": "median(off) vs median(on) over 3 runs; job 2 = the second job served by the same process"}
    (d / "metrics.json").write_text(json.dumps(m, indent=2) + "\n")
    print(f"[OK] {d.relative_to(ROOT)}/metrics.json: job-2 median {off['job2_wall_s']['median']} s -> {on['job2_wall_s']['median']} s "
          f"({m['gain']['job2_wall_reduction_pct']}%), two jobs {off['two_jobs_wall_s']['median']} -> {on['two_jobs_wall_s']['median']} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
