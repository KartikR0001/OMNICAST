"""Validate acquired datasets by decoding real audio and build auditable manifests.

Outputs (git-tracked, CC BY 4.0 source text with attribution in DATASET_CARDS.md):
  datasets/manifests/<dataset>.csv           one row per NON-TEST audio sample (brief §5.3 columns + issues)
  datasets/manifests/fleurs_parallel.csv     FLEURS n-way parallel text table, NON-TEST splits only
  datasets/manifests/locked/<dataset>_test.csv  TEST-split rows: ids, file paths and checksums ONLY
  datasets/manifests/validation_report.json  counts, durations, sample rates, issues

Test-split lock (audit finding F-08): test audio is checksummed only — never decoded — and test transcripts
are never read here. They are loaded from the raw files only inside experiments/run_final.py.

Nothing is imputed: absent metadata is written as empty (NULL) and counted.

Usage: uv run python datasets/validation/build_manifests.py fleurs librispeech_long
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
OUT = ROOT / "datasets/manifests"
REPORT = OUT / "validation_report.json"

COLUMNS = [
    "sample_id", "dataset_name", "dataset_version", "source_url", "file_path", "file_sha256",
    "language", "speaker_id", "session_id", "duration", "sample_rate", "transcript",
    "reference_translation", "source_split", "license", "annotation_status", "validation_status", "issues",
    "data_class",
]

# DATA_GOVERNANCE.md §1: manifests hold REAL research data only. Test fixtures must never enter them.
FIXTURE_MARKERS = ("tests/fixtures", "/fixtures/")


class FixtureInManifestError(ValueError):
    pass


def guard_rows(rows: list[dict]) -> None:
    """Refuse to write a manifest that contains fixture paths or a non-REAL data class."""
    for r in rows:
        fp = str(r.get("file_path", ""))
        if any(m in fp for m in FIXTURE_MARKERS) or r.get("data_class") != "REAL":
            raise FixtureInManifestError(f"non-REAL row refused: {r.get('sample_id')} ({fp}, {r.get('data_class')})")

TEST_SPLITS = frozenset({"test", "test-clean", "test-other"})
LOCKED = OUT / "locked"
LOCKED_COLUMNS = ["sample_id", "dataset_name", "dataset_version", "file_path", "file_sha256", "source_split", "data_class"]


def write_locked_csv(path: Path, rows: list[dict]) -> None:
    """Test-split rows: identifiers and checksums only (no transcript, translation or audio-derived values)."""
    for r in rows:
        assert r["source_split"] in TEST_SPLITS, r["sample_id"]
        assert set(r) == set(LOCKED_COLUMNS), sorted(set(r) ^ set(LOCKED_COLUMNS))
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=LOCKED_COLUMNS)
        w.writeheader(); w.writerows(rows)


FLEURS_REV = "70bb2e84b976b7e960aa89f1c648e09c59f894dd"
FLEURS_LANG = {"en_us": "en", "hi_in": "hi", "fr_fr": "fr", "de_de": "de", "es_419": "es"}


def decode_check(data: bytes | Path, expected_samples: int | None = None):
    """Fully decode audio; return (duration, sr, channels, issues)."""
    issues = []
    try:
        src = io.BytesIO(data) if isinstance(data, (bytes, bytearray)) else data
        x, sr = sf.read(src, dtype="float32", always_2d=True)
    except Exception as e:
        return None, None, None, [f"decode_error:{type(e).__name__}"]
    n, ch = x.shape
    if n == 0:
        issues.append("empty_audio")
    if expected_samples is not None and abs(n - expected_samples) > 1:
        issues.append(f"num_samples_mismatch:{n}!={expected_samples}")
    if not np.isfinite(x).all():
        issues.append("non_finite_samples")
    peak = float(np.abs(x).max()) if n else 0.0
    if peak >= 0.999:
        issues.append("possible_clipping")
    if n and float(np.sqrt((x ** 2).mean())) < 1e-4:
        issues.append("near_silent")
    return n / sr, sr, ch, issues


def build_fleurs(report: dict) -> None:
    base = DATA / "raw/fleurs" / FLEURS_REV / "parquet-data"
    rows, parallel, locked = [], {}, []
    test_ids: dict[str, set] = defaultdict(set)
    sha_seen: dict[str, str] = {}
    stats = defaultdict(lambda: {"n": 0, "dur": 0.0, "sr": Counter(), "issues": Counter(), "ids": set()})
    for code, lang in FLEURS_LANG.items():
        for split in ("validation", "test"):
            p = base / code / f"{split}-00000-of-00001.parquet"
            if not p.exists():
                report.setdefault("fleurs_missing_files", []).append(str(p.relative_to(DATA)))
                continue
            pf = pq.ParquetFile(p)
            idx = 0
            if split in TEST_SPLITS:
                # Checksum only: read just the id and the encoded audio bytes; never decode, never read text.
                for rg in range(pf.num_row_groups):
                    for r in pf.read_row_group(rg, columns=["id", "audio"]).to_pylist():
                        test_ids[lang].add(r["id"])
                        locked.append({
                            "sample_id": f"fleurs/{code}/{split}/{idx:05d}", "dataset_name": "FLEURS",
                            "dataset_version": f"google/fleurs@{FLEURS_REV}",
                            "file_path": f"{p.relative_to(DATA)}#row={idx}",
                            "file_sha256": hashlib.sha256(r["audio"]["bytes"]).hexdigest(),
                            "source_split": split, "data_class": "REAL",
                        })
                        idx += 1
                continue
            for rg in range(pf.num_row_groups):
                for r in pf.read_row_group(rg).to_pylist():
                    audio = r["audio"]["bytes"]
                    sha = hashlib.sha256(audio).hexdigest()
                    dur, sr, _ch, issues = decode_check(audio, r["num_samples"])
                    if sha in sha_seen:
                        issues.append(f"duplicate_audio_of:{sha_seen[sha]}")
                    sid = f"fleurs/{code}/{split}/{idx:05d}"
                    sha_seen.setdefault(sha, sid)
                    if not (r["raw_transcription"] or "").strip():
                        issues.append("missing_transcript")
                    key = (split, lang, r["id"])
                    prev = parallel.get(key)
                    if prev is not None and prev != r["raw_transcription"]:
                        issues.append("inconsistent_text_for_same_id")
                    parallel.setdefault(key, r["raw_transcription"])
                    rows.append({
                        "sample_id": sid, "dataset_name": "FLEURS", "dataset_version": f"google/fleurs@{FLEURS_REV}",
                        "source_url": f"https://huggingface.co/datasets/google/fleurs/resolve/{FLEURS_REV}/parquet-data/{code}/{p.name}",
                        "file_path": f"{p.relative_to(DATA)}#row={idx}", "file_sha256": sha,
                        "language": lang, "speaker_id": "", "session_id": "",
                        "duration": f"{dur:.3f}" if dur else "", "sample_rate": sr or "",
                        "transcript": r["raw_transcription"], "reference_translation": "",
                        "source_split": split, "license": "CC-BY-4.0",
                        "annotation_status": "gold_transcript;speaker_id_not_released;flores_id=" + str(r["id"]),
                        "validation_status": "FAIL" if any(i.startswith(("decode_error", "empty", "missing")) for i in issues) else "PASS",
                        "issues": ";".join(issues),
                    })
                    s = stats[(lang, split)]
                    s["n"] += 1; s["dur"] += dur or 0; s["sr"][sr] += 1; s["ids"].add(r["id"])
                    for i in issues:
                        s["issues"][i.split(":")[0]] += 1
                    idx += 1
    # English reference for non-English rows: gold FLoRes English text with the same id and split.
    for row in rows:
        if row["language"] != "en":
            fid = int(row["annotation_status"].rsplit("=", 1)[1])
            ref = parallel.get((row["source_split"], "en", fid))
            if ref is None:
                row["annotation_status"] += ";no_en_reference_in_same_split"
            else:
                row["reference_translation"] = ref
    write_csv(OUT / "fleurs.csv", rows)
    write_locked_csv(LOCKED / "fleurs_test.csv", locked)
    with open(OUT / "fleurs_parallel.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["flores_id", "split", "language", "raw_transcription", "data_class"])
        for (split, lang, fid), text in sorted(parallel.items(), key=lambda kv: (kv[0][0], kv[0][2], kv[0][1])):
            w.writerow([fid, split, lang, text, "REAL"])
    # Leakage: same FLoRes id in both validation and test (per language)?
    leak = {}
    for lang in FLEURS_LANG.values():
        a, b = stats[(lang, "validation")]["ids"], test_ids[lang]
        leak[lang] = len(a & b)
    en_ids = stats[("en", "validation")]["ids"]
    coverage = {f"{lang}/validation": f"{len(stats[(lang, 'validation')]['ids'] & en_ids)}/{len(stats[(lang, 'validation')]['ids'])}"
                for lang in FLEURS_LANG.values() if lang != "en"}
    report["fleurs"] = {
        "revision": FLEURS_REV,
        "per_lang_split": {f"{l}/{s}": {"samples": v["n"], "unique_sentences": len(v["ids"]), "hours": round(v["dur"] / 3600, 3),
                                         "sample_rates": dict(v["sr"]), "issues": dict(v["issues"])}
                           for (l, s), v in sorted(stats.items())},
        "val_test_id_overlap_per_lang": leak,
        "test_rows_locked": {lang: len(ids) for lang, ids in test_ids.items()},
        "test_split_policy": "checksummed only; not decoded; transcripts not read (audit F-08)",
        "en_reference_coverage_same_split": coverage,
        "speaker_id": "NOT RELEASED in this distribution (column left NULL)",
    }


def build_librispeech_long(report: dict) -> None:
    base = DATA / "raw/librispeech_long/extracted/librispeech-long"
    rows, sha_seen, text_seen, locked = [], {}, {}, []
    per = {}
    test_speakers: dict[str, set] = defaultdict(set)
    for split in ("dev-clean", "dev-other", "test-clean", "test-other"):
        listed = {}
        with open(base / split / "durations.tsv") as f:
            for line in f:
                k, d = line.rstrip("\n").split("\t")
                listed[k] = float(d)
        flacs = sorted((base / split).rglob("*.flac"))
        if split in TEST_SPLITS:
            # Checksum only: hash the FLAC bytes; never decode, never open the .txt transcript.
            for fp in flacs:
                key = str(fp.relative_to(base / split).with_suffix(""))
                test_speakers[split].add(key.split("/")[0])
                locked.append({
                    "sample_id": f"lsl/{split}/{key}", "dataset_name": "LibriSpeech-Long", "dataset_version": "v0_1",
                    "file_path": str(fp.relative_to(DATA)), "file_sha256": hashlib.sha256(fp.read_bytes()).hexdigest(),
                    "source_split": split, "data_class": "REAL",
                })
            per[split] = {"files": len(flacs), "policy": "checksummed only (audit F-08)"}
            continue
        issues_c, dur_sum, srs = Counter(), 0.0, Counter()
        for fp in flacs:
            rel = fp.relative_to(base / split).with_suffix("")
            key = str(rel)
            spk, chap, _ = key.split("/")
            raw = fp.read_bytes()
            sha = hashlib.sha256(raw).hexdigest()
            dur, sr, _ch, issues = decode_check(fp)
            txt_path = fp.with_suffix(".txt")
            text = txt_path.read_text().strip() if txt_path.exists() else ""
            if not text:
                issues.append("missing_transcript")
            if key not in listed:
                issues.append("not_in_durations_tsv")
            elif dur is not None and abs(listed[key] - dur) > 0.05:
                issues.append(f"duration_mismatch:{dur:.2f}!={listed[key]:.2f}")
            if sha in sha_seen:
                issues.append(f"duplicate_audio_of:{sha_seen[sha]}")
            th = hashlib.sha256(text.encode()).hexdigest()
            if text and th in text_seen:
                issues.append(f"duplicate_text_of:{text_seen[th]}")
            sid = f"lsl/{split}/{key}"
            sha_seen.setdefault(sha, sid); text_seen.setdefault(th, sid)
            rows.append({
                "sample_id": sid, "dataset_name": "LibriSpeech-Long", "dataset_version": "v0_1",
                "source_url": "https://storage.googleapis.com/librispeech_long/v0_1.tar.gz",
                "file_path": str(fp.relative_to(DATA)), "file_sha256": sha, "language": "en",
                "speaker_id": spk, "session_id": chap, "duration": f"{dur:.3f}" if dur else "",
                "sample_rate": sr or "", "transcript": text, "reference_translation": "",
                "source_split": split, "license": "CC-BY-4.0",
                "annotation_status": "gold_transcript;derived_from_librispeech_" + split + ";no_reference_translation",
                "validation_status": "FAIL" if any(i.startswith(("decode_error", "empty", "missing")) for i in issues) else "PASS",
                "issues": ";".join(issues),
            })
            dur_sum += dur or 0; srs[sr] += 1
            for i in issues:
                issues_c[i.split(":")[0]] += 1
        missing = set(listed) - {str(p.relative_to(base / split).with_suffix("")) for p in flacs}
        per[split] = {"files": len(flacs), "listed_in_durations_tsv": len(listed), "listed_but_missing": len(missing),
                      "hours": round(dur_sum / 3600, 3), "sample_rates": dict(srs), "issues": dict(issues_c),
                      "speakers": len({r["speaker_id"] for r in rows if r["source_split"] == split}),
                      "chapters": len({r["session_id"] for r in rows if r["source_split"] == split})}
    write_csv(OUT / "librispeech_long.csv", rows)
    write_locked_csv(LOCKED / "librispeech_long_test.csv", locked)
    # Leakage: speakers/chapters shared across splits (expected none between LibriSpeech dev/test).
    by = defaultdict(set)
    for r in rows:
        by[r["source_split"]].add(r["speaker_id"])
    for split, spk in test_speakers.items():
        by[split] |= spk
    report["librispeech_long"] = {"per_split": per,
                                  "speaker_overlap_dev_clean_vs_test_clean": len(by["dev-clean"] & by["test-clean"]),
                                  "speaker_overlap_dev_other_vs_test_other": len(by["dev-other"] & by["test-other"])}


def write_csv(path: Path, rows: list[dict]) -> None:
    for r in rows:
        r.setdefault("data_class", "REAL")
        if r.get("source_split") in TEST_SPLITS:
            raise ValueError(f"test-split row refused in open manifest {path.name}: {r.get('sample_id')}")
    guard_rows(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader(); w.writerows(rows)


def main(argv: list[str]) -> int:
    report = json.loads(REPORT.read_text()) if REPORT.exists() else {}
    for name in argv:
        {"fleurs": build_fleurs, "librispeech_long": build_librispeech_long}[name](report)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(json.dumps({k: report[k] for k in argv}, indent=1, ensure_ascii=False)[:6000])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
