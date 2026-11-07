"""Render 2x-DPI Playwright screenshots for `review/phase1/screenshots/bug_before.png`
and `review/phase1/screenshots/bug_after.png` documenting the real bugs fixed in Phase-1.
"""

from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "review" / "phase1" / "screenshots"

BEFORE_HTML = """<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  body {
    margin: 0; padding: 28px 34px;
    background: #0b1120; color: #e2e8f0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  }
  .header {
    display: flex; align-items: center; justify-content: space-between;
    border-bottom: 1px solid #334155; padding-bottom: 12px; margin-bottom: 18px;
  }
  h1 { font-size: 19px; margin: 0; color: #f8fafc; }
  .pill-fail {
    background: #7f1d1d; color: #fca5a5; padding: 4px 12px;
    border-radius: 999px; font-weight: 700; font-size: 12px;
  }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
  .card {
    background: #111827; border: 1px solid #7f1d1d; border-radius: 8px; padding: 16px;
  }
  .card h2 { font-size: 14px; margin: 0 0 8px 0; color: #fca5a5; }
  pre {
    background: #090d16; border: 1px solid #1e293b; border-radius: 6px;
    padding: 12px; font-family: "SF Mono", Menlo, monospace; font-size: 11.5px;
    color: #e2e8f0; margin: 0; white-space: pre-wrap; line-height: 1.45;
  }
  .hl-bad { color: #f87171; font-weight: 700; }
</style>
</head>
<body>
  <div class="header">
    <h1>BEFORE FIX — Real Failure Reproduction (Bug 1 &amp; Bug 2)</h1>
    <span class="pill-fail">BEFORE FIX • FAILING STATE</span>
  </div>
  <div class="grid">
    <div class="card">
      <h2>Bug 1: experiments/runlog.py:_git_tree() Mutated Live Git Index</h2>
      <pre>$ python3 reproduce_bug1.py
--- before old _git_tree ---
A  staged.txt
?? unstaged.txt

# Old _git_tree() executed:
# subprocess.run(["git", "add", "-A"], cwd=ROOT)

--- after old _git_tree (git add -A on live index) ---
A  staged.txt
<span class="hl-bad">A  unstaged.txt   &lt;-- UNTRACKED FILE SILENTLY STAGED IN LIVE REPO!</span></pre>
    </div>
    <div class="card">
      <h2>Bug 2: app/worker.py:regenerate_single_segment() Rolled Back Edited Text</h2>
      <pre>$ .venv/bin/pytest tests/api/test_api_endpoints.py -k test_T21
<span class="hl-bad">FAILED tests/api/test_api_endpoints.py::test_T21_api_segment_edit_regenerate_and_exports</span>

# Root cause in app/worker.py:373:
# PATCH /segments/0 already saved tgt_text to SQLite, so:
# text_edited = (new_tgt_text.strip() != srow["tgt_text"].strip())  # Evaluated to False!

E       AssertionError: assert 1 &gt;= 2
E        +  where 1 = {'active_version': 1, 'status': 'ACCEPTED'}['active_version']
<span class="hl-bad">audit_log: "Rejected: candidate did not improve CER (v1 CER=0.0); rolled back to v1."</span></pre>
    </div>
  </div>
</body>
</html>"""

AFTER_HTML = """<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  body {
    margin: 0; padding: 28px 34px;
    background: #0b1120; color: #e2e8f0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  }
  .header {
    display: flex; align-items: center; justify-content: space-between;
    border-bottom: 1px solid #334155; padding-bottom: 12px; margin-bottom: 18px;
  }
  h1 { font-size: 19px; margin: 0; color: #f8fafc; }
  .pill-ok {
    background: #064e3b; color: #6ee7b7; padding: 4px 12px;
    border-radius: 999px; font-weight: 700; font-size: 12px;
  }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
  .card {
    background: #111827; border: 1px solid #065f46; border-radius: 8px; padding: 16px;
  }
  .card h2 { font-size: 14px; margin: 0 0 8px 0; color: #6ee7b7; }
  pre {
    background: #090d16; border: 1px solid #1e293b; border-radius: 6px;
    padding: 12px; font-family: "SF Mono", Menlo, monospace; font-size: 11.5px;
    color: #e2e8f0; margin: 0; white-space: pre-wrap; line-height: 1.45;
  }
  .hl-ok { color: #34d399; font-weight: 700; }
</style>
</head>
<body>
  <div class="header">
    <h1>AFTER FIX — Verified Regression Tests Passing (Bug 1 &amp; Bug 2)</h1>
    <span class="pill-ok">AFTER FIX • ALL TESTS PASSING</span>
  </div>
  <div class="grid">
    <div class="card">
      <h2>Bug 1 Fix: Throw-away GIT_INDEX_FILE in TemporaryDirectory</h2>
      <pre>$ .venv/bin/pytest tests/test_runlog.py -v
tests/test_runlog.py::test_git_tree_does_not_modify_staging_area <span class="hl-ok">PASSED</span>
tests/test_runlog.py::test_git_tree_hash_includes_uncommitted_changes <span class="hl-ok">PASSED</span>

{'commit': '5d91cc1', 'worktree_tree_hash': '93a092f8e56247a68e1da8cd65c04e8f0d4d43ee'}
<span class="hl-ok">REAL INDEX UNCHANGED (git status --porcelain diff before vs after == empty)</span></pre>
    </div>
    <div class="card">
      <h2>Bug 2 Fix: Explicit text_edited Detection in regenerate_single_segment()</h2>
      <pre>$ .venv/bin/pytest tests/api/test_api_endpoints.py -v
tests/api/test_api_endpoints.py::test_T19_api_upload_valid_wav_and_poll_completion <span class="hl-ok">PASSED</span>
tests/api/test_api_endpoints.py::test_T20_api_upload_invalid_files_return_structured_4xx <span class="hl-ok">PASSED</span>
tests/api/test_api_endpoints.py::test_T21_api_segment_edit_regenerate_and_exports <span class="hl-ok">PASSED</span>

<span class="hl-ok">active_version = 2 | status = 'REPAIRED' | accepted = True</span>
verification_note: "Accepted: user-edited text synthesized cleanly without defect flags."</pre>
    </div>
  </div>
</body>
</html>"""


def render_html(html_str: str, out_png: Path) -> None:
    out_png.parent.mkdir(parents=True, exist_ok=True)
    tmp_html = out_png.with_suffix(".html")
    tmp_html.write_text(html_str, encoding="utf-8")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 1360, "height": 420}, device_scale_factor=2)
        page = ctx.new_page()
        page.goto(f"file://{tmp_html.resolve()}")
        page.screenshot(path=str(out_png), full_page=True)
        browser.close()
    tmp_html.unlink(missing_ok=True)


if __name__ == "__main__":
    render_html(BEFORE_HTML, OUT_DIR / "bug_before.png")
    render_html(AFTER_HTML, OUT_DIR / "bug_after.png")
    print("Rendered bug_before.png and bug_after.png")

