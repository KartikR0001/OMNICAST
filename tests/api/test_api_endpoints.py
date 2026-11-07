"""API tests for FastAPI routes (R1, R6, R7, R8, R9, R10)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from fastapi.testclient import TestClient

from ai.base import ComponentResult
from app.main import create_app


class FastStubRegistry:
    """Lightweight deterministic registry for API contract tests (real models tested in integration)."""

    def __init__(self) -> None:
        self.cfg: dict[str, Any] = {"memory": {"unload_inloop_asr_before_tts": False}}

    def get_asr(self) -> Any:
        class _ASR:
            def transcribe(self, path_or_audio: Any, language: str = "en") -> ComponentResult:
                return ComponentResult(
                    output="When you call someone far away, you use a satellite.",
                    model_id="stub-whisper",
                    seconds=0.01,
                    extra={
                        "segments": [
                            {
                                "start": 0.0,
                                "end": 1.6,
                                "text": "When you call someone far away, you use a satellite.",
                            }
                        ]
                    },
                )

        return _ASR()

    def unload_asr(self) -> None:
        pass

    def get_mt(self) -> Any:
        class _MT:
            def translate(self, text: str, src: str, tgt: str, **kwargs: Any) -> ComponentResult:
                out = (
                    "जब आप किसी को दूर से कॉल करते हैं, तो आप उपग्रह का उपयोग करते हैं।"
                    if tgt == "hi"
                    else "Quand vous appelez quelqu'un au loin, vous utilisez un satellite."
                )
                return ComponentResult(
                    output=out,
                    model_id="stub-nllb",
                    seconds=0.01,
                    extra={"sequence_score": -0.15},
                )

        return _MT()

    def get_tts(self, provider: str | None = None) -> Any:
        class _TTS:
            def synthesize(
                self,
                text: str,
                lang: str,
                prompt_wav: str,
                out_wav: str | Path,
                seed: int = 0,
                **kwargs: Any,
            ) -> ComponentResult:
                sr = 16000
                dur = 1.5
                t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
                sig = 0.25 * np.sin(2 * np.pi * 240.0 * t)
                sf.write(out_wav, sig, sr, subtype="PCM_16")
                return ComponentResult(
                    output=str(out_wav),
                    model_id="stub-tts",
                    seconds=0.01,
                    extra={"audio_seconds": dur, "seed": seed},
                )

        return _TTS()

    def get_eval_asr(self) -> Any:
        class _MMS:
            def transcribe(self, audio_16k: Any, lang: str) -> ComponentResult:
                out = (
                    "जब आप किसी को दूर से कॉल करते हैं तो आप उपग्रह का उपयोग करते हैं"
                    if lang == "hi"
                    else "quand vous appelez quelqu'un au loin vous utilisez un satellite"
                )
                return ComponentResult(output=out, model_id="stub-mms", seconds=0.01, extra={})

        return _MMS()

    def close(self) -> None:
        pass


def _make_wav_bytes(tmp_path: Path) -> bytes:
    wav = tmp_path / "valid.wav"
    sr = 16000
    t = np.linspace(0, 1.6, int(sr * 1.6), endpoint=False, dtype=np.float32)
    sf.write(wav, 0.25 * np.sin(2 * np.pi * 300.0 * t), sr, subtype="PCM_16")
    return wav.read_bytes()


def test_T19_api_upload_valid_returns_202_and_completes(tmp_path: Path, observe) -> None:
    """R1/R9/R10 positive: POST /api/projects returns 202 Accepted and job transitions to COMPLETED."""
    app = create_app(
        storage_dir=tmp_path / "storage",
        registry=FastStubRegistry(),  # type: ignore[arg-type]
        sync_jobs=True,
    )
    client = TestClient(app)
    wav_bytes = _make_wav_bytes(tmp_path)

    res = client.post(
        "/api/projects",
        files={"file": ("clip.wav", wav_bytes, "audio/wav")},
        data={"target_lang": "hi", "tts_provider": "mms_tts"},
    )
    assert res.status_code == 202
    payload = res.json()
    project_id = payload["project_id"]
    assert payload["status"] == "QUEUED"

    detail_res = client.get(f"/api/projects/{project_id}")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["status"] == "COMPLETED"
    assert len(detail["segments"]) == 1
    observe(post_status_code=res.status_code, post_status=payload["status"], final_status=detail["status"], n_segments=len(detail["segments"]))


def test_T20_api_upload_bad_files_return_400_and_415_with_reason(tmp_path: Path, observe) -> None:
    """R1/R9 negative: POST /api/projects returns 400 on 0-byte and 415 on spoofed .wav with structured reason."""
    app = create_app(
        storage_dir=tmp_path / "storage",
        registry=FastStubRegistry(),  # type: ignore[arg-type]
        sync_jobs=True,
    )
    client = TestClient(app)

    r_empty = client.post(
        "/api/projects",
        files={"file": ("empty.wav", b"", "audio/wav")},
        data={"target_lang": "hi"},
    )
    assert r_empty.status_code == 400
    assert r_empty.json()["error_code"] == "EMPTY_FILE"

    r_spoof = client.post(
        "/api/projects",
        files={"file": ("spoofed.wav", b"not a real riff wave file", "audio/wav")},
        data={"target_lang": "hi"},
    )
    assert r_spoof.status_code == 415
    assert r_spoof.json()["error_code"] == "INVALID_SIGNATURE"
    observe(empty=(r_empty.status_code, r_empty.json()["error_code"]), spoofed=(r_spoof.status_code, r_spoof.json()["error_code"]))


def test_T21_api_segment_edit_regenerate_and_exports(tmp_path: Path, observe) -> None:
    """R7/R8 positive: PATCH segment text, POST regenerate, GET audio & GET /export/wav and /export/srt."""
    app = create_app(
        storage_dir=tmp_path / "storage",
        registry=FastStubRegistry(),  # type: ignore[arg-type]
        sync_jobs=True,
    )
    client = TestClient(app)
    wav_bytes = _make_wav_bytes(tmp_path)

    res = client.post(
        "/api/projects",
        files={"file": ("clip.wav", wav_bytes, "audio/wav")},
        data={"target_lang": "fr", "tts_provider": "mms_tts"},
    )
    project_id = res.json()["project_id"]

    patch_res = client.patch(
        f"/api/projects/{project_id}/segments/0",
        json={"tgt_text": "Bonjour le monde depuis un satellite."},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["segments"][0]["tgt_text"] == "Bonjour le monde depuis un satellite."

    regen_res = client.post(
        f"/api/projects/{project_id}/segments/0/regenerate",
        json={"tgt_text": "Bonjour le monde depuis un satellite."},
    )
    assert regen_res.status_code == 200
    seg0 = regen_res.json()["segment"]
    assert seg0["active_version"] >= 2
    assert len(seg0["repair_actions"]) >= 1

    src_audio = client.get(f"/api/projects/{project_id}/segments/0/audio/source")
    tgt_audio = client.get(f"/api/projects/{project_id}/segments/0/audio/target")
    assert src_audio.status_code == 200 and len(src_audio.content) > 100
    assert tgt_audio.status_code == 200 and len(tgt_audio.content) > 100

    exp_wav = client.get(f"/api/projects/{project_id}/export/wav")
    exp_srt = client.get(f"/api/projects/{project_id}/export/srt")
    assert exp_wav.status_code == 200 and exp_wav.headers["content-type"].startswith("audio/wav")
    assert exp_srt.status_code == 200 and "Bonjour le monde depuis un satellite." in exp_srt.text

    assert client.get("/").status_code == 200
    assert client.get(f"/projects/{project_id}").status_code == 200
    observe(regen_active_version=seg0["active_version"], regen_status=seg0["status"], export_wav_status=exp_wav.status_code, export_srt_status=exp_srt.status_code)
