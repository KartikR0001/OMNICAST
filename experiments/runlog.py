"""Run provenance: every experiment run gets an immutable directory with config, environment,
code-tree hash and dataset-manifest hashes. Existing run directories are never overwritten."""
from __future__ import annotations

import hashlib
import json
import platform
import resource
import subprocess
import sys
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "experiments/results"
PKGS = ["torch", "transformers", "mlx", "mlx-whisper", "numpy", "soundfile", "librosa", "jiwer", "sacrebleu", "pyarrow"]


def _git_tree(root: Path = ROOT) -> dict:
    """Commit + hash of the working tree (incl. uncommitted changes) without touching the user's index.

    Bug fix (bugs.md #1): the previous version ran `git add -A` on the live index, silently
    staging every file in the repo whenever an experiment started. We now stage into a
    throw-away index file seeded from the real one, so the real staging area is never modified.
    """
    import os
    import shutil
    import tempfile

    try:
        head = subprocess.run(["git", "rev-parse", "--verify", "-q", "HEAD"], cwd=root,
                              capture_output=True, text=True).stdout.strip() or None
        git_dir = Path(subprocess.run(["git", "rev-parse", "--absolute-git-dir"], cwd=root,
                                      capture_output=True, text=True, check=True).stdout.strip())
        with tempfile.TemporaryDirectory() as td:
            tmp_index = Path(td) / "index"
            if (git_dir / "index").exists():
                shutil.copy2(git_dir / "index", tmp_index)  # seed => fast (stat cache reused)
            env = {**os.environ, "GIT_INDEX_FILE": str(tmp_index)}
            # REPRO (bugs.md #1): defect re-introduced on throwaway branch — stages into the LIVE index.
            subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
            tree = subprocess.run(["git", "write-tree"], cwd=root, capture_output=True,
                                  text=True, check=True).stdout.strip()
        return {"commit": head, "worktree_tree_hash": tree}
    except Exception as e:
        return {"error": str(e)}


def _sha(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def new_run(name: str, config: dict) -> Path:
    rid = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + "_" + name
    d = RESULTS / rid
    d.mkdir(parents=True, exist_ok=False)
    pk = {}
    for p in PKGS:
        try:
            pk[p] = metadata.version(p)
        except metadata.PackageNotFoundError:
            pk[p] = None
    env = {
        "run_id": rid, "started_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "python": sys.version, "platform": platform.platform(), "machine": platform.machine(),
        "cpu": subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip(),
        "mem_bytes": int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout.strip() or 0),
        "packages": pk, "code": _git_tree(),
        "manifests": {p.name: _sha(p) for p in sorted((ROOT / "datasets/manifests").glob("*.csv"))},
    }
    (d / "config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False))
    (d / "environment.json").write_text(json.dumps(env, indent=2))
    return d


def peak_rss_bytes() -> int:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss  # bytes on macOS
