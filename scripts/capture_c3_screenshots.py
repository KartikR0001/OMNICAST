"""Start the live FastAPI application and capture all 6 Checkpoint C3 screenshots
at 2x DPI using Playwright (`review/phase1/screenshots/c3/01_*.png` .. `06_*.png`).
"""

from __future__ import annotations

import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
C3_DIR = ROOT / "review" / "phase1" / "screenshots" / "c3"
PORT = 8765
BASE_URL = f"http://127.0.0.1:{PORT}"


def wait_for_server(timeout_s: float = 20.0) -> None:
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout_s:
        try:
            with urllib.request.urlopen(f"{BASE_URL}/api/projects", timeout=2.0) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.25)
    raise RuntimeError(f"FastAPI server on {BASE_URL} did not become ready within {timeout_s}s")


def main() -> None:
    C3_DIR.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        [
            str(ROOT / ".venv" / "bin" / "uvicorn"),
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(PORT),
        ],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        wait_for_server()
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                viewport={"width": 1440, "height": 920},
                device_scale_factor=2,
            )
            page = context.new_page()

            # 1. 01_projects.png — Main dashboard with completed FLEURS & LibriSpeech-Long projects
            page.goto(f"{BASE_URL}/", wait_until="networkidle")
            page.wait_for_timeout(400)
            page.screenshot(path=str(C3_DIR / "01_projects.png"), full_page=False)
            print("[OK] 01_projects.png")

            # 2. 02_upload_validation_error.png — Upload a real spoofed .wav file and capture structured 415 alert
            with tempfile.TemporaryDirectory() as td:
                bad_wav = Path(td) / "spoofed_text_payload.wav"
                bad_wav.write_text("This is plain text masquerading as a RIFF WAVE audio file.\n" * 8, encoding="utf-8")
                page.set_input_files("#file-input", str(bad_wav))
                page.click("#submit-btn")
                page.wait_for_selector("#upload-alert:not(.hidden)", timeout=8000)
                page.wait_for_timeout(300)
                page.screenshot(path=str(C3_DIR / "02_upload_validation_error.png"), full_page=False)
                print("[OK] 02_upload_validation_error.png")

            # 3. 03_job_progress.png — Trigger a real upload of fleurs_en_val_1548.wav and capture live job monitor banner
            real_wav = ROOT / "datasets" / "derived" / "phase1_dev_wavs" / "fleurs_en_val_1548.wav"
            page.goto(f"{BASE_URL}/", wait_until="networkidle")
            page.set_input_files("#file-input", str(real_wav))
            page.select_option("#target-lang", "hi")
            page.click("#submit-btn")
            page.wait_for_selector("#active-job-banner:not(.hidden)", timeout=8000)
            page.wait_for_timeout(250)
            page.screenshot(path=str(C3_DIR / "03_job_progress.png"), full_page=False)
            print("[OK] 03_job_progress.png")

            # 4. 04_review_flags.png — Review page showing per-segment defect flags, editable translation, and D1-D4 metrics
            page.goto(f"{BASE_URL}/projects/fleurs_val_1556_hi", wait_until="networkidle")
            page.wait_for_timeout(800)
            page.locator("#segments-studio-card").scroll_into_view_if_needed()
            page.wait_for_timeout(300)
            page.screenshot(path=str(C3_DIR / "04_review_flags.png"), full_page=False)
            print("[OK] 04_review_flags.png")

            # 5. 05_repair_log.png — Per-segment Module-2 Repair Audit Trail showing before/after CER & COMMITTED v2
            page.goto(f"{BASE_URL}/projects/lsl_dev_128104_0001_fr", wait_until="networkidle")
            page.wait_for_timeout(800)
            page.locator("#segment-4").scroll_into_view_if_needed()
            page.wait_for_timeout(300)
            page.screenshot(path=str(C3_DIR / "05_repair_log.png"), full_page=False)
            print("[OK] 05_repair_log.png")

            # 6. 06_export.png — Reconstructed master waveform canvas, master audio player, summary counters, and WAV/SRT export bar
            page.goto(f"{BASE_URL}/projects/lsl_dev_128104_0001_hi", wait_until="networkidle")
            page.wait_for_timeout(1000)
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(300)
            page.screenshot(path=str(C3_DIR / "06_export.png"), full_page=False)
            print("[OK] 06_export.png")

            browser.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    main()
