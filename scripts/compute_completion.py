"""Completion % derived from passing tests (Phase-1 finish F1; closes audit F-16).

Inputs
  review/phase1/completion_weights.md   weight table pre-declared in the Phase-1 build prompt (markdown table)
  design/traceability.csv         R-ID -> test IDs
  review/phase1/junit.xml         results of the current suite (HEAD)
  scripts/build_testcases.py      CATALOG: test ID -> pytest function

Rules
  * a requirement item is PASS only if it has >= 1 mapped test and every mapped test PASSED in the junit being scored
    (a mapped test absent at that commit is MISSING, i.e. not passed);
  * the TESTSUITE item is PASS only if the junit has >= MIN_TESTS tests and none failed / errored / was skipped;
  * every Phase-2 item counts as 0.

Checkpoints: for each tag in CHECKPOINT_TAGS the tagged commit is checked out as a detached git worktree under
/tmp (outside the repo), the untracked inputs the tests need (dev data in datasets/derived and data; local ffmpeg in .tools) are symlinked in, and that
commit's own test suite is run with the project's .venv. Its junit is kept in review/phase1/checkpoint_runs/ and
scored with the same rules. A tag that does not exist is recorded as "no tag — not computed".

Output: review/phase1/completion.json

  .venv/bin/python scripts/compute_completion.py [--rerun-checkpoints]
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_testcases import CATALOG

WEIGHTS = ROOT / "review/phase1/completion_weights.md"
TRACE = ROOT / "design/traceability.csv"
JUNIT = ROOT / "review/phase1/junit.xml"
OUT = ROOT / "review/phase1/completion.json"
CKPT_DIR = ROOT / "review/phase1/checkpoint_runs"
CHECKPOINT_TAGS = ("checkpoint-c1", "checkpoint-c2", "checkpoint-c3")
MIN_TESTS = 25
UNTRACKED_TEST_INPUTS = ("datasets/derived", "data", ".tools")  # gitignored dev data + local ffmpeg/envs (never test splits)


def _git(*args: str, cwd: Path = ROOT, check: bool = True) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=check).stdout.strip()


def read_weights(path: Path = WEIGHTS) -> list[dict]:
    """Rows of the markdown table whose header starts with `| item_id |`."""
    rows, header = [], None
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            header = None if header and not line.strip() else header
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells[0] == "item_id":
            header = cells
        elif header and not set(cells[0]) <= set("-: "):
            rows.append(dict(zip(header, cells)))
    if not rows:
        raise SystemExit(f"[FAIL] no weight table found in {path}")
    return rows


def junit_results(path: Path) -> dict:
    root = ET.parse(path).getroot()
    suite = root if root.tag == "testsuite" else root.find("testsuite")
    res: dict[str, str] = {}
    for tc in root.iter("testcase"):
        name = tc.get("name", "").split("[")[0]
        if any(c.tag in ("failure", "error") for c in tc):
            res[name] = "FAIL"
        elif any(c.tag == "skipped" for c in tc):
            res[name] = "SKIP"
        else:
            res[name] = "PASS"
    return {"tests": res, "n_tests": int(suite.get("tests")), "failures": int(suite.get("failures")),
            "errors": int(suite.get("errors")), "skipped": int(suite.get("skipped")), "timestamp": suite.get("timestamp")}


def score(junit: dict, weights: list[dict], trace: dict[str, list[str]]) -> dict:
    items, earned, total = [], 0.0, 0.0
    for w in weights:
        wt = float(w["weight"])
        total += wt
        item = {"item_id": w["item_id"], "phase": int(w["phase"]), "kind": w["kind"], "weight": wt}
        if w["kind"] == "phase2":
            item.update(status="FAIL", reason="Phase-2 item: counts as 0 in Phase-1", evidence_tests=[])
        elif w["kind"] == "test_suite":
            bad = junit["failures"] + junit["errors"] + junit["skipped"]
            ok = junit["n_tests"] >= MIN_TESTS and bad == 0
            item.update(status="PASS" if ok else "FAIL", evidence_tests=[],
                        reason=f"{junit['n_tests']} tests, {bad} not passed (needs >= {MIN_TESTS}, all passing)")
        else:
            tids = trace.get(w["item_id"], [])
            ev = []
            for t in tids:
                func = CATALOG[t][1] if t in CATALOG else None
                ev.append({"test_id": t, "test": f"{CATALOG[t][0]}::{func}" if func else None,
                           "result": junit["tests"].get(func, "MISSING") if func else "UNCATALOGUED"})
            ok = bool(ev) and all(e["result"] == "PASS" for e in ev)
            item.update(status="PASS" if ok else "FAIL", evidence_tests=ev,
                        reason="all mapped tests passed" if ok else
                        ("no mapped test" if not ev else "mapped tests not all passed: "
                         + ", ".join(f"{e['test_id']}={e['result']}" for e in ev if e["result"] != "PASS")))
        if item["status"] == "PASS":
            earned += wt
        items.append(item)
    p1 = [i for i in items if i["phase"] == 1]
    return {"percent": round(100.0 * earned / total, 1), "weight_earned": earned, "weight_total": total,
            "phase1_items_passed": sum(i["status"] == "PASS" for i in p1), "phase1_items": len(p1), "items": items}


def run_checkpoint(tag: str, rerun: bool) -> dict:
    commit = _git("rev-parse", "--verify", "-q", tag + "^{commit}", check=False)
    if not commit:
        return {"tag": tag, "status": "no tag — not computed"}
    CKPT_DIR.mkdir(parents=True, exist_ok=True)
    junit_out, meta_out, log_out = (CKPT_DIR / f"{tag}.junit.xml", CKPT_DIR / f"{tag}.run.json", CKPT_DIR / f"{tag}.pytest.log")
    if not rerun and junit_out.exists() and meta_out.exists() and json.loads(meta_out.read_text())["commit"] == commit:
        meta = json.loads(meta_out.read_text())
    else:
        wt = Path("/tmp") / f"omnicast_{tag}_{commit[:7]}"
        if wt.exists():
            _git("worktree", "remove", "--force", str(wt), check=False)
            shutil.rmtree(wt, ignore_errors=True)
        _git("worktree", "add", "--detach", str(wt), commit)
        try:
            for rel in UNTRACKED_TEST_INPUTS:
                if (ROOT / rel).exists() and not (wt / rel).exists():
                    (wt / rel).parent.mkdir(parents=True, exist_ok=True)
                    (wt / rel).symlink_to(ROOT / rel)
            cmd = [str(ROOT / ".venv/bin/python"), "-m", "pytest", "-v", "-p", "no:cacheprovider", f"--junitxml={junit_out}", "tests"]
            env = {**os.environ, "PYTHONPATH": str(wt), "PYTHONDONTWRITEBYTECODE": "1"}
            t0, started = time.perf_counter(), datetime.now(UTC).isoformat(timespec="seconds")
            proc = subprocess.run(cmd, cwd=wt, env=env, capture_output=True, text=True)
            log_out.write_text(proc.stdout + proc.stderr, encoding="utf-8")
            meta = {"tag": tag, "commit": commit, "worktree": str(wt), "command": " ".join(cmd), "cwd": str(wt),
                    "symlinked_untracked_inputs": list(UNTRACKED_TEST_INPUTS), "pytest_exit_code": proc.returncode,
                    "started_utc": started, "wall_seconds": round(time.perf_counter() - t0, 1),
                    "junit": str(junit_out.relative_to(ROOT)), "log": str(log_out.relative_to(ROOT))}
            meta_out.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        finally:
            _git("worktree", "remove", "--force", str(wt), check=False)
            shutil.rmtree(wt, ignore_errors=True)
    return {"tag": tag, "status": "computed", "commit": commit, "run": str(meta_out.relative_to(ROOT)), "junit_path": meta["junit"]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rerun-checkpoints", action="store_true")
    a = ap.parse_args(argv)
    weights = read_weights()
    trace = {r["req_id"]: [t for t in r["test_ids"].split(";") if t] for r in csv.DictReader(TRACE.open(encoding="utf-8"))}
    hj = junit_results(JUNIT)
    head = {"junit_timestamp": hj["timestamp"], "n_tests": hj["n_tests"], **score(hj, weights, trace)}
    checkpoints = []
    for tag in CHECKPOINT_TAGS:
        c = run_checkpoint(tag, a.rerun_checkpoints)
        if c["status"] == "computed":
            j = junit_results(ROOT / c["junit_path"])
            c.update(n_tests=j["n_tests"], not_passed=j["failures"] + j["errors"] + j["skipped"], **score(j, weights, trace))
        checkpoints.append(c)
    out = {
        "generated_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "generator": "scripts/compute_completion.py",
        "weights": {"file": "review/phase1/completion_weights.md", "source": "pre-declared in the Phase-1 build prompt (owner)",
                    "phase1_total": sum(float(w["weight"]) for w in weights if w["phase"] == "1"),
                    "phase2_total": sum(float(w["weight"]) for w in weights if w["phase"] == "2")},
        "rules": {"requirement": "PASS iff >= 1 mapped test and all mapped tests PASS", "min_tests": MIN_TESTS,
                  "phase2": "counts as 0"},
        "head": {"commit": _git("rev-parse", "HEAD"), "junit": str(JUNIT.relative_to(ROOT)), **head},
        "checkpoints": checkpoints,
    }
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[OK] {OUT.relative_to(ROOT)}: HEAD {head['percent']}% ({head['phase1_items_passed']}/{head['phase1_items']} Phase-1 items); "
          + "; ".join(f"{c['tag']}: {c.get('percent', c['status'])}" for c in checkpoints))
    return 0


if __name__ == "__main__":
    sys.exit(main())
