"""Acquire LibriSpeech-Long v0_1 from the official GCS URL listed in the DeepMind README.

No checksum is published in the README; integrity is checked against the MD5 that
Google Cloud Storage returns in the x-goog-hash header, and our SHA-256 is recorded.
Extraction is path-traversal safe.
"""
from __future__ import annotations

import sys
import tarfile
from pathlib import Path

import requests

from common import DATA_ROOT, file_hashes, gcs_md5, http_download, log_acquisition

URL = "https://storage.googleapis.com/librispeech_long/v0_1.tar.gz"
RELEASE = "v0_1"
LICENSE = "CC-BY-4.0 (DeepMind materials and underlying LibriSpeech)"


def safe_extract(tar: tarfile.TarFile, dest: Path) -> int:
    dest = dest.resolve()
    n = 0
    for m in tar.getmembers():
        target = (dest / m.name).resolve()
        if not str(target).startswith(str(dest)) or m.issym() or m.islnk():
            raise RuntimeError(f"unsafe tar member: {m.name}")
    tar.extractall(dest, filter="data")
    n = len(tar.getmembers())
    return n


def main() -> int:
    out = DATA_ROOT / "raw/librispeech_long"
    archive = out / "v0_1.tar.gz"
    headers = http_download(URL, archive)
    head = requests.head(URL, timeout=60).headers
    publisher_md5 = gcs_md5(dict(head))
    h = file_hashes(archive, ("sha256", "md5"))
    ok = publisher_md5 is not None and h["md5"] == publisher_md5
    log_acquisition({
        "dataset": "LibriSpeech-Long", "release": RELEASE, "source_url": URL,
        "local_path": str(archive.relative_to(DATA_ROOT)), "bytes": archive.stat().st_size,
        "sha256": h["sha256"], "publisher_checksum": {"type": "gcs-x-goog-hash-md5", "value": publisher_md5},
        "checksum_match": ok, "license": LICENSE,
        "note": "README publishes no checksum; GCS object MD5 used.",
    })
    print(f"[{'OK' if ok else 'CHECKSUM FAIL'}] md5={h['md5']} gcs={publisher_md5} sha256={h['sha256']}")
    if not ok:
        return 1
    with tarfile.open(archive, "r:gz") as tar:
        n = safe_extract(tar, out / "extracted")
    print(f"extracted {n} members")
    return 0


if __name__ == "__main__":
    sys.exit(main())
