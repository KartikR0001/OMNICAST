"""End-to-end integration test on a real FLEURS en_us validation clip (R1-R6, R8, R11).

DEV_CLIP_ID is the single source of truth for which clip T22 runs (audit finding F-02).
Observed values are recorded via the `observe` fixture; testcases.csv is generated from them.
"""

from __future__ import annotations

import csv
from pathlib import Path

import soundfile as sf

from ai.registry import ModelRegistry
from app.db import init_db
from app.models import get_project_detail
from app.worker import create_project_from_file, run_pipeline_job

ROOT = Path(__file__).resolve().parents[2]
DEV_CLIP_ID = "1531"
DEV_MANIFEST = ROOT / "datasets/manifests/phase1_dev.csv"
DEV_WAV = ROOT / f"datasets/derived/phase1_dev_wavs/fleurs_en_val_{DEV_CLIP_ID}.wav"


def test_T22_integration_real_fleurs_validation_clip_hi_and_fr(tmp_path: Path, observe) -> None:
    """R1-R6, R8, R11 integration: run full pipeline with real WhisperMLX, NLLB, MMSTTS, MMSCTC on FLEURS validation clip."""
    rows = {r["flores_id"]: r for r in csv.DictReader(DEV_MANIFEST.open(encoding="utf-8"))}
    assert DEV_CLIP_ID in rows, f"clip {DEV_CLIP_ID} not in {DEV_MANIFEST.name}"
    assert rows[DEV_CLIP_ID]["source_split"] == "validation"
    assert DEV_WAV.exists(), f"Missing extracted validation clip: {DEV_WAV}"

    storage_dir = tmp_path / "storage"
    init_db(storage_dir)

    registry = ModelRegistry()
    observed: dict[str, dict] = {}
    try:
        for tgt_lang in ("hi", "fr"):
            created = create_project_from_file(
                src_path=DEV_WAV,
                target_lang=tgt_lang,
                tts_provider="mms_tts",
                storage_root=storage_dir,
            )
            pid = created["id"]

            detail = run_pipeline_job(
                project_id=pid,
                registry=registry,
                storage_root=storage_dir,
                enable_quality_repair=True,
            )
            assert detail["status"] == "COMPLETED"
            export_wav = Path(detail["out_wav_path"])
            export_srt = Path(detail["out_srt_path"])
            assert export_wav.exists() and export_wav.stat().st_size > 1000
            assert export_srt.exists() and export_srt.stat().st_size > 10

            wav_info = sf.info(export_wav)
            assert wav_info.samplerate == 16000
            assert wav_info.duration > 1.0

            fetched = get_project_detail(pid, storage_dir)
            assert fetched is not None
            assert fetched["status"] == "COMPLETED"
            assert len(fetched["segments"]) >= 1
            cers = []
            for seg in fetched["segments"]:
                assert seg["src_text"].strip() != ""
                assert seg["tgt_text"].strip() != ""
                assert seg["active_quality"] is not None
                cer = seg["active_quality"]["cer"]
                assert cer is not None, "D1 CER must be computed (not NULL) for real TTS output"
                assert 0.0 <= cer <= 1.0, f"D1 CER out of [0, 1]: {cer}"
                cers.append(cer)
            observed[tgt_lang] = {
                "status": fetched["status"],
                "n_segments": len(fetched["segments"]),
                "out_duration_s": round(float(wav_info.duration), 3),
                "segment_cer": [round(c, 4) for c in cers],
            }
    finally:
        registry.close()

    observe(clip=f"fleurs_en_val_{DEV_CLIP_ID}", split="validation", **observed)
