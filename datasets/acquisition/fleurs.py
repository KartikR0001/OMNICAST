"""Acquire Google FLEURS parquet shards from the official HF repo at a pinned revision.

Integrity: each file's SHA-256 is compared with the Git-LFS SHA-256 published by
the Hugging Face Hub for that exact revision. Mismatch => file deleted, run fails.

Usage: uv run python datasets/acquisition/fleurs.py --langs en_us hi_in --splits validation test
"""
from __future__ import annotations

import argparse
import shutil
import sys

from huggingface_hub import HfApi, hf_hub_download

from common import DATA_ROOT, file_hashes, log_acquisition

REPO = "google/fleurs"
REVISION = "70bb2e84b976b7e960aa89f1c648e09c59f894dd"  # pinned 2026-11-07 (lastModified 2026-05-15)
LICENSE = "CC-BY-4.0"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--langs", nargs="+", required=True)
    ap.add_argument("--splits", nargs="+", default=["validation", "test"])
    args = ap.parse_args(argv)

    info = HfApi().dataset_info(REPO, revision=REVISION, files_metadata=True)
    lfs = {s.rfilename: s for s in info.siblings}
    out_dir = DATA_ROOT / "raw/fleurs" / REVISION
    failures = 0
    for lang in args.langs:
        for split in args.splits:
            rel = f"parquet-data/{lang}/{split}-00000-of-00001.parquet"
            meta = lfs.get(rel)
            if meta is None or meta.lfs is None:
                print(f"[MISSING] {rel} not in repo at {REVISION}", file=sys.stderr)
                failures += 1
                continue
            expected = meta.lfs.sha256 if hasattr(meta.lfs, "sha256") else meta.lfs["sha256"]
            path = hf_hub_download(REPO, rel, repo_type="dataset", revision=REVISION, local_dir=out_dir)
            from pathlib import Path
            p = Path(path)
            got = file_hashes(p)["sha256"]
            ok = got == expected
            log_acquisition({
                "dataset": "FLEURS", "release": f"{REPO}@{REVISION}", "language": lang, "split": split,
                "source_url": f"https://huggingface.co/datasets/{REPO}/resolve/{REVISION}/{rel}",
                "local_path": str(p.relative_to(DATA_ROOT)), "bytes": p.stat().st_size,
                "sha256": got, "publisher_checksum": {"type": "git-lfs-sha256", "value": expected},
                "checksum_match": ok, "license": LICENSE,
            })
            print(f"[{'OK' if ok else 'SHA MISMATCH'}] {rel} {p.stat().st_size} bytes")
            if not ok:
                p.unlink()
                failures += 1
    cache = out_dir / ".cache"
    if cache.exists():
        shutil.rmtree(cache)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
