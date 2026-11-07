"""Render bug before/after figures from REAL captured log files (audit finding F-01).

The renderer accepts only a pathlib.Path to an existing log file. It embeds a contiguous line range of the log
verbatim (HTML-escaped) — the relevant lines, so the figure stays legible on a slide — and stamps the SHA-256 of
the FULL log, the line range shown and the git commit recorded on the log's second line in the figure footer.
There is no code path that renders typed-in text.

Logs live in review/phase1/bug_evidence/ and were captured by running the regression tests on
throwaway branches that re-introduce each defect (repro/bug-1, repro/bug-2) and on the fixed branch.
"""
from __future__ import annotations

import hashlib
import html
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "review" / "phase1" / "bug_evidence"
OUT_DIR = ROOT / "review" / "phase1" / "screenshots"

# (log, png, title, (first_line, last_line) shown — 1-based, inclusive; None = whole log)
FIGURES = [
    ("bug1_before.log", "bug1_before.png", "Bug 1 — reproduced after the fix by re-introducing the defect", (26, 43)),
    ("bug1_after.log", "bug1_after.png", "Bug 1 — regression tests on the fixed code", None),
    ("bug2_before.log", "bug2_before.png", "Bug 2 — reproduced after the fix by re-introducing the defect", (43, 55)),
    ("bug2_after.log", "bug2_after.png", "Bug 2 — regression test on the fixed code", None),
]


def select_lines(text: str, line_range: tuple[int, int] | None) -> tuple[str, int, int, int]:
    """Return (excerpt, first, last, total) for a 1-based inclusive range of the log; reject out-of-range crops."""
    lines = text.splitlines()
    first, last = line_range or (1, len(lines))
    if not (1 <= first <= last <= len(lines)):
        raise ValueError(f"line range {first}-{last} outside the log (1-{len(lines)})")
    return "\n".join(lines[first - 1:last]), first, last, len(lines)


def validate_log_path(log_path: Path) -> tuple[str, str, str]:
    """Return (text, sha256, commit) for an existing log file; reject anything else."""
    if not isinstance(log_path, Path):
        raise TypeError(f"render_log_figure() takes a pathlib.Path to a captured log, got {type(log_path).__name__}")
    if not log_path.is_file():
        raise FileNotFoundError(f"captured log not found: {log_path}")
    raw = log_path.read_bytes()
    text = raw.decode("utf-8")
    lines = text.splitlines()
    commit = lines[1].strip() if len(lines) > 1 else ""
    if len(commit) != 40 or any(c not in "0123456789abcdef" for c in commit):
        raise ValueError(f"{log_path.name}: line 2 must be the 40-char commit hash the log was captured at")
    return text, hashlib.sha256(raw).hexdigest(), commit


def _html(title: str, text: str, sha: str, commit: str, rel: str, span: str) -> str:
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
body {{ margin:0; padding:22px 28px; background:#0b1120; color:#e2e8f0; font-family:-apple-system,Segoe UI,sans-serif; }}
h1 {{ font-size:17px; margin:0 0 12px 0; color:#f8fafc; }}
pre {{ background:#090d16; border:1px solid #1e293b; border-radius:6px; padding:12px; font:11px/1.45 Menlo,monospace;
       white-space:pre-wrap; word-break:break-all; margin:0; }}
.foot {{ margin-top:10px; font:10.5px Menlo,monospace; color:#94a3b8; }}
</style></head><body><h1>{html.escape(title)}</h1><pre>{html.escape(text)}</pre>
<div class="foot">source: {html.escape(rel)} ({span}) &nbsp;|&nbsp; sha256 of full log: {sha}<br>commit: {commit}</div></body></html>"""


def render_log_figure(log_path: Path, out_png: Path, title: str, line_range: tuple[int, int] | None = None) -> Path:
    text, sha, commit = validate_log_path(log_path)
    excerpt, first, last, total = select_lines(text, line_range)
    span = f"lines {first}–{last} of {total}"
    from playwright.sync_api import sync_playwright

    rel = str(log_path.resolve().relative_to(ROOT)) if log_path.resolve().is_relative_to(ROOT) else str(log_path)
    tmp_html = out_png.with_suffix(".html")
    tmp_html.write_text(_html(title, excerpt, sha, commit, rel, span), encoding="utf-8")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 980, "height": 300}, device_scale_factor=2)
        page.goto(f"file://{tmp_html.resolve()}")
        page.screenshot(path=str(out_png), full_page=True)
        browser.close()
    tmp_html.unlink()
    return out_png


def main() -> None:
    for log_name, png_name, title, line_range in FIGURES:
        out = render_log_figure(EVIDENCE / log_name, OUT_DIR / png_name, title, line_range)
        print(f"[OK] {out.relative_to(ROOT)} <- bug_evidence/{log_name}")


if __name__ == "__main__":
    main()
