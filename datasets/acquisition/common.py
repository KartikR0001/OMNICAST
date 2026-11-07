"""Shared helpers for auditable dataset acquisition.

Every download is appended to datasets/registry/acquisition_log.jsonl with the
source URL, release identifier, acquisition timestamp, local path, size and
SHA-256, plus whatever checksum the publisher provides and whether it matched.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import platform
from datetime import datetime, timezone
from pathlib import Path

import requests
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = Path(os.environ.get("OMNICAST_DATA", ROOT / "data"))
LOG_PATH = ROOT / "datasets/registry/acquisition_log.jsonl"


def file_hashes(path: Path, algos=("sha256",), chunk=8 * 1024 * 1024) -> dict[str, str]:
    hs = {a: hashlib.new(a) for a in algos}
    with open(path, "rb") as f:
        while b := f.read(chunk):
            for h in hs.values():
                h.update(b)
    return {a: h.hexdigest() for a, h in hs.items()}


def http_download(url: str, dest: Path) -> dict:
    """Resumable streaming download. Returns response headers of the final request."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    head = requests.head(url, allow_redirects=True, timeout=60)
    head.raise_for_status()
    total = int(head.headers.get("Content-Length", 0))
    if dest.exists() and dest.stat().st_size == total:
        return dict(head.headers)
    start = part.stat().st_size if part.exists() else 0
    headers = {"Range": f"bytes={start}-"} if start else {}
    with requests.get(url, stream=True, headers=headers, timeout=120) as r:
        r.raise_for_status()
        mode = "ab" if start and r.status_code == 206 else "wb"
        if mode == "wb":
            start = 0
        with open(part, mode) as f, tqdm(total=total, initial=start, unit="B", unit_scale=True, desc=dest.name) as bar:
            for b in r.iter_content(chunk_size=1024 * 1024):
                f.write(b)
                bar.update(len(b))
    if total and part.stat().st_size != total:
        raise IOError(f"size mismatch for {url}: {part.stat().st_size} != {total}")
    part.rename(dest)
    return dict(head.headers)


def gcs_md5(headers: dict) -> str | None:
    """Extract hex MD5 from a Google Cloud Storage x-goog-hash header, if present."""
    for part in headers.get("x-goog-hash", "").split(","):
        k, _, v = part.strip().partition("=")
        if k == "md5" and v:
            return base64.b64decode(v + "==").hex()
    return None


def log_acquisition(record: dict) -> None:
    record = {
        "acquired_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "host": platform.node(),
        **record,
    }
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_PATH, "a") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
