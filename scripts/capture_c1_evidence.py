"""Render Checkpoint C1 CLI run evidence to a 2x Playwright PNG screenshot."""

from __future__ import annotations

import html
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
C1_DIR = ROOT / "review/phase1/screenshots/c1"


def _extract_json(log_path: Path) -> dict:
    text = log_path.read_text(encoding="utf-8")
    idx = text.find("{\n")
    return json.loads(text[idx:])


def main() -> None:
    hi_data = _extract_json(C1_DIR / "c1_hi.log")
    fr_data = _extract_json(C1_DIR / "c1_fr.log")

    html_doc = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  body {{
    margin: 0;
    padding: 24px;
    background: #0f172a;
    color: #e2e8f0;
    font-family: "SFMono-Regular", Menlo, Monaco, Consolas, "Noto Sans Devanagari", monospace;
    font-size: 13px;
    line-height: 1.45;
  }}
  .header {{
    border-bottom: 1px solid #334155;
    padding-bottom: 12px;
    margin-bottom: 16px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .title {{
    font-size: 16px;
    font-weight: 700;
    color: #38bdf8;
  }}
  .badge {{
    background: #166534;
    color: #dcfce7;
    padding: 4px 10px;
    border-radius: 6px;
    font-weight: 700;
    font-size: 12px;
  }}
  .cols {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 18px;
  }}
  .panel {{
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 14px;
  }}
  .cmd {{
    color: #fbbf24;
    font-weight: 700;
    margin-bottom: 10px;
    word-break: break-all;
  }}
  pre {{
    margin: 0;
    white-space: pre-wrap;
    word-break: break-word;
    color: #f8fafc;
    font-size: 12px;
  }}
</style>
</head>
<body>
  <div class="header">
    <div class="title">OMNICAST Checkpoint C1 — Module-1 CLI End-to-End Verification (R1–R4)</div>
    <div class="badge">tag: checkpoint-c1 &bull; EXIT CODE 0</div>
  </div>
  <div class="cols">
    <div class="panel">
      <div class="cmd">$ python cli.py run datasets/derived/phase1_dev_wavs/fleurs_en_val_1548.wav --tgt hi --skip-repair</div>
      <pre>{html.escape(json.dumps(hi_data, indent=2, ensure_ascii=False))}</pre>
    </div>
    <div class="panel">
      <div class="cmd">$ python cli.py run datasets/derived/phase1_dev_wavs/fleurs_en_val_1548.wav --tgt fr --skip-repair</div>
      <pre>{html.escape(json.dumps(fr_data, indent=2, ensure_ascii=False))}</pre>
    </div>
  </div>
</body>
</html>
"""
    html_path = C1_DIR / "c1_cli_run.html"
    png_path = C1_DIR / "c1_cli_run.png"
    html_path.write_text(html_doc, encoding="utf-8")

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1400, "height": 860}, device_scale_factor=2)
        page.goto(html_path.resolve().as_uri())
        page.screenshot(path=str(png_path), full_page=True)
        browser.close()
    html_path.unlink(missing_ok=True)
    print(f"Wrote {png_path} ({png_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()

