"""Render Mermaid (.mmd) diagrams to .svg and 2x-scale .png using @mermaid-js/mermaid-cli@11.4.2 (MIT licence)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MMDC = ROOT / ".tools/mermaid/node_modules/.bin/mmdc"


def find_chromium() -> str | None:
    cache = Path.home() / "Library/Caches/ms-playwright"
    for p in sorted(cache.glob("chromium*/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"), reverse=True):
        if p.exists():
            return str(p)
    for p in sorted(cache.glob("chromium_headless_shell*/chrome-headless-shell-mac-arm64/chrome-headless-shell"), reverse=True):
        if p.exists():
            return str(p)
    return None


def render_dir(target_dir: Path, only: str | None = None) -> int:
    target_dir = target_dir.resolve()
    chrome = find_chromium()
    pptr_cfg = target_dir / ".puppeteer.json"
    cfg = {"args": ["--no-sandbox", "--disable-setuid-sandbox"]}
    if chrome:
        cfg["executablePath"] = chrome
    pptr_cfg.write_text(json.dumps(cfg))

    failures = 0
    try:
        for mmd in sorted(target_dir.glob(only or "*.mmd")):
            svg = mmd.with_suffix(".svg")
            png = mmd.with_suffix(".png")
            for out, extra in [(svg, []), (png, ["-s", "3" if only else "2", "-b", "white"])]:
                cmd = [str(MMDC), "-p", str(pptr_cfg), "-i", str(mmd), "-o", str(out), *extra]
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
                if r.returncode != 0 or not out.exists():
                    print(f"[FAIL] {out.name}: {r.stderr}", file=sys.stderr)
                    failures += 1
                else:
                    print(f"[OK] {out.relative_to(ROOT)} ({out.stat().st_size} bytes)")
    finally:
        if pptr_cfg.exists():
            pptr_cfg.unlink()
    return 1 if failures else 0


if __name__ == "__main__":
    targets = [Path(a) for a in sys.argv[1:]] or [ROOT / "design/v1"]
    rc = 0
    for d in targets:
        rc |= render_dir(d) if d.is_dir() else render_dir(d.parent, only=d.name)
    sys.exit(rc)
