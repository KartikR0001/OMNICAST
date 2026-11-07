"""Shared pytest configuration.

`observe` fixture (audit finding F-02): tests record the values they actually observed.
When pytest is run with `--observations=PATH`, every call appends one JSON line
{test_function, nodeid, utc, git_commit, values} to PATH (the file is truncated once per session).
Without the option the fixture is a no-op, so ordinary test runs never touch review evidence.
scripts/build_testcases.py builds review/phase1/testcases.csv ONLY from these observations
plus junit.xml — no hand-typed "actual" values.
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

_OBS_STATE: dict[str, Any] = {"path": None, "commit": None}


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--observations",
        action="store",
        default=None,
        help="Append observed test values as JSON lines to this file (truncated at session start).",
    )


def pytest_configure(config: pytest.Config) -> None:
    obs = config.getoption("--observations")
    if obs:
        p = Path(obs)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("", encoding="utf-8")
        _OBS_STATE["path"] = p
        try:
            _OBS_STATE["commit"] = subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True
            ).stdout.strip()
        except Exception:
            _OBS_STATE["commit"] = None


def _jsonable(v: Any) -> Any:
    if isinstance(v, (str, int, float, bool)) or v is None:
        return v
    if isinstance(v, (list, tuple)):
        return [_jsonable(x) for x in v]
    if isinstance(v, dict):
        return {str(k): _jsonable(x) for k, x in v.items()}
    try:
        return float(v)  # numpy scalars
    except Exception:
        return str(v)


@pytest.fixture
def observe(request: pytest.FixtureRequest):
    """Return observe(**values): records real observed values for the running test."""

    def _observe(**values: Any) -> None:
        path = _OBS_STATE["path"]
        if path is None:
            return
        rec = {
            "test_function": request.node.originalname or request.node.name,
            "nodeid": request.node.nodeid,
            "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "git_commit": _OBS_STATE["commit"],
            "values": _jsonable(values),
        }
        with Path(path).open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    return _observe
