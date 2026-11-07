"""The review-document guard must reject untraceable numbers, deny-listed claims and fake timestamps (audit §3)."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import review_facts as F


def _docs(tmp_path: Path, text: str) -> tuple[Path, Path]:
    import docx
    import pptx

    d = docx.Document()
    d.add_paragraph(text)
    dp, pp = tmp_path / "r.docx", tmp_path / "p.pptx"
    d.save(str(dp))
    pptx.Presentation().save(str(pp))
    return dp, pp


def _traced_value() -> str:
    rows = list(csv.DictReader(F.TRACE_CSV.open(encoding="utf-8")))
    return next(r["value"] for r in rows if r["kind"] == "json" and len(r["value"]) >= 4)


def test_guard_rejects_untraceable_number(tmp_path: Path, observe) -> None:
    traced = {r["value"] for r in csv.DictReader(F.TRACE_CSV.open(encoding="utf-8"))}
    n = next(f"{k}.{k + 7}" for k in range(911, 10_000) if f"{k}.{k + 7}" not in traced)
    with pytest.raises(SystemExit) as exc:
        F.check_documents(*_docs(tmp_path, f"Caching gave a {n}x speed-up."))
    assert n in str(exc.value)
    observe(rejected="number absent from number_trace.csv")


def test_guard_rejects_deny_phrase_without_pointer(tmp_path: Path, observe) -> None:
    with pytest.raises(SystemExit) as exc:
        F.check_documents(*_docs(tmp_path, "Phase-1 closes the gap left by prior work."))
    assert "closes the gap" in str(exc.value)
    observe(rejected="deny-listed phrase without pointer")


def test_guard_rejects_timestamp_not_in_git(tmp_path: Path, observe) -> None:
    with pytest.raises(SystemExit) as exc:
        F.check_documents(*_docs(tmp_path, "Checkpoint committed 2026-01-01 09:09."))
    assert "not found in git log" in str(exc.value)
    observe(rejected="timestamp absent from git log")


def test_guard_accepts_traced_number_with_pointer(tmp_path: Path, observe) -> None:
    v = _traced_value()
    F.check_documents(*_docs(tmp_path, f"The measured value was {v} (review/phase1/number_trace.csv)."))
    observe(accepted=v)


def test_guard_checks_viva_markdown(tmp_path: Path, observe) -> None:
    traced = {r["value"] for r in csv.DictReader(F.TRACE_CSV.open(encoding="utf-8"))}
    n = next(f"{k}.{k + 3}" for k in range(707, 10_000) if f"{k}.{k + 3}" not in traced)
    md = tmp_path / "viva_prep.md"
    md.write_text(f"## 2. Notes\n\nThe registry made jobs {n}x faster.\n", encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        F.check_documents(*_docs(tmp_path, "No numbers here."), extra_md=[md])
    assert "viva_prep.md:L3" in str(exc.value) and n in str(exc.value)
    observe(rejected="untraced number in viva markdown", line="L3")
