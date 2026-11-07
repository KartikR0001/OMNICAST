"""Prove the traceability guard bites (Phase-1 finish B3): run it on TEMP COPIES of the review pack.

1. Copy the built report (.docx), slides (.pptx) and viva notes (.md) to a temporary directory.
2. Run the guard on the unmodified copies -> must PASS.
3. Inject one sentence with a number that has no row in number_trace.csv into the copied report -> must FAIL,
   naming that number.
The real files are never touched. Everything the guard prints is written to review/phase1/guard_proof.log.

  .venv/bin/python scripts/prove_guard.py
"""
from __future__ import annotations

import contextlib
import csv
import hashlib
import io
import shutil
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import review_facts as F

P = ROOT / "review/phase1"
SOURCES = (P / "OMNICAST_Phase1_Report.docx", P / "OMNICAST_Phase1_Presentation.pptx", P / "viva_prep.md")
LOG = P / "guard_proof.log"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _run(docx_p: Path, pptx_p: Path, md: Path) -> tuple[str, str]:
    out = io.StringIO()
    status = "PASS"
    with contextlib.redirect_stdout(out):
        try:
            F.check_documents(docx_p, pptx_p, extra_md=[md])  # no result_path: never overwrites guard_result.json
        except SystemExit as e:
            status = "FAIL"
            out.write(str(e) + "\n")
    return status, out.getvalue()


def main() -> int:
    import docx

    traced = {r["value"] for r in csv.DictReader(F.TRACE_CSV.open(encoding="utf-8"))}
    fake = next(f"{k}.{k + 7}" for k in range(911, 10_000) if f"{k}.{k + 7}" not in traced)
    sentence = f"Caching made every job {fake}x faster."
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    lines = [f"# scripts/prove_guard.py  {datetime.now(UTC).isoformat(timespec='seconds')}  HEAD {commit}"]
    with tempfile.TemporaryDirectory(prefix="omnicast_guard_") as td:
        tmp = Path(td)
        copies = [Path(shutil.copy2(s, tmp / s.name)) for s in SOURCES]
        for s, c in zip(SOURCES, copies):
            lines.append(f"copy {s.relative_to(ROOT)} sha256={_sha(s)} -> {c}")
        status, text = _run(*copies)
        lines += ["", "## run 1: unmodified copies (expected PASS)", f"guard status: {status}", text.strip()]
        ok_clean = status == "PASS"
        d = docx.Document(str(copies[0]))
        d.add_paragraph(sentence)
        d.save(str(copies[0]))
        lines += ["", f"## run 2: report copy with one injected sentence (expected FAIL): {sentence!r}",
                  f"injected copy sha256={_sha(copies[0])}"]
        status, text = _run(*copies)
        lines += [f"guard status: {status}", text.strip()]
        ok_fail = status == "FAIL" and fake in text
    for s in SOURCES:
        lines.append(f"real file unchanged: {s.relative_to(ROOT)} sha256={_sha(s)}")
    verdict = "PROOF OK" if ok_clean and ok_fail else "PROOF FAILED"
    lines.append(f"\n{verdict}: clean copies pass, the injected untraceable number {fake} is rejected")
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[{verdict}] {LOG.relative_to(ROOT)}")
    return 0 if verdict == "PROOF OK" else 1


if __name__ == "__main__":
    sys.exit(main())
