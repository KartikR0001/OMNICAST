"""Test-split lock (audit finding F-08).

Fails if any non-locked manifest contains a test-split row, if a locked manifest carries anything beyond
ids/paths/checksums, if any code outside experiments/run_final.py references the locked manifests' transcript
loaders, or if run_final.py runs without a valid committed analysis plan. Never reads test-split content.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFESTS = ROOT / "datasets/manifests"
TEST_SPLITS = {"test", "test-clean", "test-other"}
LOCKED_COLUMNS = ["sample_id", "dataset_name", "dataset_version", "file_path", "file_sha256", "source_split", "data_class"]


def test_open_manifests_have_no_test_rows(observe) -> None:
    checked = {}
    for path in sorted(MANIFESTS.glob("*.csv")):
        with path.open(encoding="utf-8") as f:
            reader = csv.DictReader(f)
            split_cols = [c for c in ("source_split", "split") if c in (reader.fieldnames or [])]
            assert split_cols, f"{path.name} has no split column"
            n = 0
            for row in reader:
                for c in split_cols:
                    assert row[c] not in TEST_SPLITS, f"{path.name}: test-split row {row.get('sample_id') or row.get('flores_id')}"
                assert "/test/" not in row.get("sample_id", "") and "/test-" not in row.get("sample_id", "")
                n += 1
        checked[path.name] = n
    observe(open_manifest_rows=checked)


def test_locked_manifests_hold_ids_and_checksums_only(observe) -> None:
    counts = {}
    for path in sorted((MANIFESTS / "locked").glob("*.csv")):
        with path.open(encoding="utf-8") as f:
            reader = csv.DictReader(f)
            assert reader.fieldnames == LOCKED_COLUMNS, f"{path.name}: unexpected columns {reader.fieldnames}"
            counts[path.name] = sum(1 for row in reader if row["source_split"] in TEST_SPLITS)
    assert counts, "no locked manifests found"
    observe(locked_rows=counts)


def test_only_run_final_loads_test_transcripts(observe) -> None:
    loaders = ("load_fleurs_test_transcripts", "load_lsl_test_transcripts")
    offenders = []
    for py in ROOT.rglob("*.py"):
        rel = py.relative_to(ROOT)
        if rel.parts[0] in (".venv", ".tools", "audit", "data") or rel in (Path("experiments/run_final.py"), Path("tests/test_split_lock.py")):
            continue
        if any(name in py.read_text(encoding="utf-8", errors="ignore") for name in loaders):
            offenders.append(str(rel))
    assert offenders == [], offenders
    observe(offenders=offenders)


def test_manifest_writer_refuses_test_rows(tmp_path: Path, observe) -> None:
    import pytest

    sys.path.insert(0, str(ROOT / "datasets/validation"))
    from build_manifests import COLUMNS, write_csv

    row = {c: "x" for c in COLUMNS}
    row.update({"file_path": "raw/fleurs/x.parquet#row=0", "data_class": "REAL", "source_split": "test"})
    with pytest.raises(ValueError) as exc:
        write_csv(tmp_path / "open.csv", [row])
    assert not (tmp_path / "open.csv").exists()
    observe(raised=type(exc.value).__name__)


def test_run_final_refuses_without_committed_plan(tmp_path: Path, observe) -> None:
    sys.path.insert(0, str(ROOT))
    from experiments.run_final import main

    rc_missing = main(["--analysis-plan", str(tmp_path / "plan.md"), "--plan-sha256", "0" * 64])
    plan = ROOT / "experiments" / "_untracked_plan_for_test.md"
    plan.write_text("not committed", encoding="utf-8")
    try:
        rc_untracked = main(["--analysis-plan", str(plan), "--plan-sha256", "0" * 64])
    finally:
        plan.unlink()
    assert rc_missing == 2 and rc_untracked == 2
    observe(missing_plan_exit=rc_missing, untracked_plan_exit=rc_untracked)
