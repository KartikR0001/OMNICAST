"""Completion % is derived from passing tests only (Phase-1 finish F1, audit F-16)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import compute_completion as C

WEIGHTS = [
    {"item_id": "R1", "phase": "1", "kind": "requirement", "weight": "1"},
    {"item_id": "R2", "phase": "1", "kind": "requirement", "weight": "1"},
    {"item_id": "TESTSUITE", "phase": "1", "kind": "test_suite", "weight": "1"},
    {"item_id": "WP1", "phase": "2", "kind": "phase2", "weight": "1"},
]


def _junit(results: dict[str, str]) -> dict:
    bad = sum(v != "PASS" for v in results.values())
    return {"tests": results, "n_tests": len(results), "failures": bad, "errors": 0, "skipped": 0, "timestamp": None}


def test_item_needs_all_mapped_tests_passing(observe) -> None:
    f01, f02, f10 = (C.CATALOG[t][1] for t in ("T01", "T02", "T10"))
    s = C.score(_junit({f01: "PASS", f02: "FAIL", f10: "PASS"}), WEIGHTS, {"R1": ["T01", "T02"], "R2": ["T10", "T11"]})
    status = {i["item_id"]: i["status"] for i in s["items"]}
    assert status == {"R1": "FAIL", "R2": "FAIL", "TESTSUITE": "FAIL", "WP1": "FAIL"}
    assert s["percent"] == 0.0
    observe(R1_one_failing=status["R1"], R2_one_missing=status["R2"], percent=s["percent"])


def test_phase2_counts_zero_and_suite_needs_min_tests(observe) -> None:
    passing = {C.CATALOG[f"T{i:02d}"][1]: "PASS" for i in range(1, C.MIN_TESTS + 1)}
    s = C.score(_junit(passing), WEIGHTS, {"R1": ["T01"], "R2": []})
    status = {i["item_id"]: i["status"] for i in s["items"]}
    assert status == {"R1": "PASS", "R2": "FAIL", "TESTSUITE": "PASS", "WP1": "FAIL"}
    assert s["percent"] == 50.0
    small = C.score(_junit(dict(list(passing.items())[: C.MIN_TESTS - 1])), WEIGHTS, {"R1": ["T01"], "R2": []})
    assert {i["item_id"]: i["status"] for i in small["items"]}["TESTSUITE"] == "FAIL"
    observe(percent_with_2_of_4_items=s["percent"], suite_below_min=small["items"][2]["status"])
