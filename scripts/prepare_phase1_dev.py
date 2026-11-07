"""Prepare the 20-clip FLEURS en_us validation dev subset (seed=20261107) and extract real WAVs."""

from __future__ import annotations

import csv
import io
import random
from pathlib import Path

import pyarrow.parquet as pq
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
FLEURS_MANIFEST = ROOT / "datasets/manifests/fleurs.csv"
FLEURS_PARALLEL = ROOT / "datasets/manifests/fleurs_parallel.csv"
OUT_MANIFEST = ROOT / "datasets/manifests/phase1_dev.csv"
OUT_WAV_DIR = ROOT / "datasets/derived/phase1_dev_wavs"
SEED = 20261107
N_CLIPS = 20


def main() -> None:
    OUT_WAV_DIR.mkdir(parents=True, exist_ok=True)

    # Load parallel gold translations for validation split only
    gold_by_flores: dict[int, dict[str, str]] = {}
    with FLEURS_PARALLEL.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["split"] != "validation":
                continue
            fid = int(row["flores_id"])
            gold_by_flores.setdefault(fid, {})[row["language"]] = row["raw_transcription"]

    # Load FLEURS en_us validation rows from fleurs.csv
    candidates: list[dict[str, str]] = []
    seen_flores: set[int] = set()
    with FLEURS_MANIFEST.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["language"] != "en" or row["source_split"] != "validation":
                continue
            assert row["source_split"] == "validation", "TEST SPLIT GUARD VIOLATION"
            ann = row["annotation_status"]
            fid = None
            for part in ann.split(";"):
                if part.startswith("flores_id="):
                    fid = int(part.split("=", 1)[1])
            if fid is None or fid in seen_flores:
                continue
            if fid in gold_by_flores and "hi" in gold_by_flores[fid] and "fr" in gold_by_flores[fid]:
                seen_flores.add(fid)
                row_copy = dict(row)
                row_copy["flores_id"] = str(fid)
                row_copy["gold_hi"] = gold_by_flores[fid]["hi"]
                row_copy["gold_fr"] = gold_by_flores[fid]["fr"]
                candidates.append(row_copy)

    candidates.sort(key=lambda r: int(r["flores_id"]))
    rng = random.Random(SEED)
    selected = rng.sample(candidates, N_CLIPS)
    selected.sort(key=lambda r: int(r["flores_id"]))

    # Extract real WAVs from the validation parquet file
    parquet_rel, _ = selected[0]["file_path"].split("#row=")
    parquet_path = ROOT / "data" / parquet_rel
    assert "validation" in str(parquet_path) and "test" not in str(parquet_path)
    table = pq.read_table(parquet_path)
    audio_col = table["audio"].to_pylist()

    fieldnames = [
        "sample_id",
        "flores_id",
        "source_split",
        "language",
        "duration",
        "sample_rate",
        "wav_path",
        "transcript",
        "gold_hi",
        "gold_fr",
        "file_sha256",
        "data_class",
    ]
    out_rows = []
    for item in selected:
        _, row_idx_str = item["file_path"].split("#row=")
        row_idx = int(row_idx_str)
        audio_bytes = audio_col[row_idx]["bytes"]
        arr, sr = sf.read(io.BytesIO(audio_bytes), dtype="float32")
        fid = int(item["flores_id"])
        wav_file = OUT_WAV_DIR / f"fleurs_en_val_{fid:04d}.wav"
        sf.write(wav_file, arr, sr, subtype="PCM_16")
        out_rows.append(
            {
                "sample_id": item["sample_id"],
                "flores_id": str(fid),
                "source_split": "validation",
                "language": "en",
                "duration": item["duration"],
                "sample_rate": str(sr),
                "wav_path": str(wav_file.relative_to(ROOT)),
                "transcript": item["transcript"],
                "gold_hi": item["gold_hi"],
                "gold_fr": item["gold_fr"],
                "file_sha256": item["file_sha256"],
                "data_class": "REAL",
            }
        )

    with OUT_MANIFEST.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(out_rows)

    print(f"Wrote {len(out_rows)} validation clips to {OUT_MANIFEST} and extracted WAVs to {OUT_WAV_DIR}")


if __name__ == "__main__":
    main()
