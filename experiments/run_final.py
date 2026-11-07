"""Single-shot held-out evaluation entry point — the ONLY code allowed to load test-split transcripts (audit F-08).

Test-split rows live in datasets/manifests/locked/ with ids, paths and checksums only. Transcripts are loaded
from the raw files (FLEURS parquet `raw_transcription`; LibriSpeech-Long `.txt`) by the loaders below, and only
after the guard has accepted a pre-registered analysis plan:

  .venv/bin/python experiments/run_final.py --analysis-plan PATH --plan-sha256 HEX

The guard refuses unless PATH exists, is committed in git with no uncommitted changes, and its SHA-256 equals
HEX. In Phase-1 no analysis plan exists, so this script always refuses. The Phase-2 evaluation itself (WP4)
is not implemented yet; after the guard passes the script stops with NotImplementedError rather than
inventing an evaluation.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
LOCKED = ROOT / "datasets/manifests/locked"


class AnalysisPlanError(RuntimeError):
    pass


def check_analysis_plan(plan: Path, expected_sha256: str) -> None:
    if not plan.is_file():
        raise AnalysisPlanError(f"analysis plan not found: {plan}")
    rel = plan.resolve().relative_to(ROOT)
    tracked = subprocess.run(["git", "ls-files", "--error-unmatch", str(rel)], cwd=ROOT, capture_output=True)
    if tracked.returncode != 0:
        raise AnalysisPlanError(f"analysis plan is not committed in git: {rel}")
    dirty = subprocess.run(["git", "status", "--porcelain", "--", str(rel)], cwd=ROOT, capture_output=True, text=True)
    if dirty.stdout.strip():
        raise AnalysisPlanError(f"analysis plan has uncommitted changes: {rel}")
    actual = hashlib.sha256(plan.read_bytes()).hexdigest()
    if actual != expected_sha256.lower():
        raise AnalysisPlanError(f"analysis plan hash mismatch: {actual} != {expected_sha256}")


def _locked_rows(name: str) -> list[dict]:
    with (LOCKED / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_fleurs_test_transcripts() -> dict[str, str]:  # pragma: no cover - only after the guard
    """sample_id -> raw_transcription, read from the raw parquet files listed in the locked manifest."""
    import pyarrow.parquet as pq

    out: dict[str, str] = {}
    by_file: dict[str, list[tuple[str, int]]] = {}
    for r in _locked_rows("fleurs_test.csv"):
        path, row = r["file_path"].split("#row=")
        by_file.setdefault(path, []).append((r["sample_id"], int(row)))
    for path, items in by_file.items():
        col = pq.read_table(DATA / path, columns=["raw_transcription"]).column(0).to_pylist()
        for sid, row in items:
            out[sid] = col[row]
    return out


def load_lsl_test_transcripts() -> dict[str, str]:  # pragma: no cover - only after the guard
    out = {}
    for r in _locked_rows("librispeech_long_test.csv"):
        out[r["sample_id"]] = (DATA / r["file_path"]).with_suffix(".txt").read_text(encoding="utf-8").strip()
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--analysis-plan", type=Path, required=True)
    ap.add_argument("--plan-sha256", required=True)
    a = ap.parse_args(argv)
    try:
        check_analysis_plan(a.analysis_plan, a.plan_sha256)
    except AnalysisPlanError as e:
        print(f"[REFUSED] {e}", file=sys.stderr)
        return 2
    raise NotImplementedError("Phase-2 WP4 held-out evaluation is not implemented yet.")


if __name__ == "__main__":
    sys.exit(main())
