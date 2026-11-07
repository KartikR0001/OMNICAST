"""End-to-end integration test on a real FLEURS en_us validation clip (R1-R6, R8, R11)."""

from __future__ import annotations

from pathlib import Path

import soundfile as sf

from ai.registry import ModelRegistry
from app.db import init_db
from app.models import get_project_detail
from app.worker import create_project_from_file, run_pipeline_job

ROOT = Path(__file__).resolve().parents[2]
DEV_WAV = ROOT / "datasets/derived/phase1_dev_wavs/fleurs_en_val_1531.wav"


def test_T22_integration_real_fleurs_validation_clip_hi_and_fr(tmp_path: Path) -> None:
    """R1-R6, R8, R11 integration: run full pipeline with real WhisperMLX, NLLB, MMSTTS, MMSCTC on FLEURS validation clip."""
    assert DEV_WAV.exists(), f"Missing extracted validation clip: {DEV_WAV}"
    assert "val" in DEV_WAV.name and "test" not in DEV_WAV.name

    storage_dir = tmp_path / "storage"
    init_db(storage_dir)

    registry = ModelRegistry()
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
            for seg in fetched["segments"]:
                assert seg["src_text"].strip() != ""
                assert seg["tgt_text"].strip() != ""
                assert seg["active_quality"] is not None
                assert seg["active_quality"]["cer"] is not None
    finally:
        registry.close()
