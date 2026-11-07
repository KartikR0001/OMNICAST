"""Guard for audit finding F-01: bug figures may only be rendered from an existing captured log file."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from render_bug_screenshots import (
    EVIDENCE,
    FIGURES,
    render_log_figure,
    select_lines,
    validate_log_path,
)


def test_renderer_rejects_typed_text_string(tmp_path: Path, observe) -> None:
    with pytest.raises(TypeError) as exc:
        render_log_figure("FAILED tests/x.py - assert 1 >= 2", tmp_path / "x.png", "typed")  # type: ignore[arg-type]
    observe(raised=type(exc.value).__name__)


def test_renderer_rejects_missing_file(tmp_path: Path, observe) -> None:
    with pytest.raises(FileNotFoundError) as exc:
        render_log_figure(tmp_path / "does_not_exist.log", tmp_path / "x.png", "missing")
    observe(raised=type(exc.value).__name__)


def test_renderer_rejects_log_without_commit_line(tmp_path: Path, observe) -> None:
    log = tmp_path / "no_commit.log"
    log.write_text("$ pytest\nnot-a-commit\n", encoding="utf-8")
    with pytest.raises(ValueError) as exc:
        validate_log_path(log)
    observe(raised=type(exc.value).__name__)


def test_committed_bug_logs_are_valid_captures(observe) -> None:
    seen = {}
    for log_name, _png, _title, _range in FIGURES:
        text, sha, commit = validate_log_path(EVIDENCE / log_name)
        assert len(sha) == 64 and len(commit) == 40
        assert ("FAILED" in text) if "before" in log_name else ("FAILED" not in text and "PASSED" in text)
        excerpt = select_lines(text, _range)[0]  # the cropped figure still shows the failing assertion / the pass
        assert ("\nE " in "\n" + excerpt) if "before" in log_name else ("PASSED" in excerpt)
        seen[log_name] = commit[:12]
    observe(**seen)
