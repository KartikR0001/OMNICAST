"""Unit tests for quality.detectors, quality.policy, and quality.repair (R5, R6, R11, R12)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

from ai.base import ComponentResult
from ai.registry import ModelRegistry
from quality.detectors import (
    QualityReportData,
    compute_acoustic_metrics,
    evaluate_segment,
)
from quality.policy import RepairPolicy
from quality.repair import RepairEngine


class StubHeldoutASR:
    def __init__(self, responses: list[str]) -> None:
        self.responses = list(responses)
        self.calls = 0

    def transcribe(self, audio_16k: Any, lang: str) -> ComponentResult:
        idx = min(self.calls, len(self.responses) - 1)
        self.calls += 1
        return ComponentResult(output=self.responses[idx], model_id="stub-mms", seconds=0.01, extra={})


def test_T13_detector_clipping_silence_and_empty_audio(tmp_path: Path, observe) -> None:
    """R5 unit: compute_acoustic_metrics and evaluate_segment detect clipping, silence, and missing/empty audio."""
    sr = 16000
    t = np.linspace(0, 1.0, sr, endpoint=False, dtype=np.float32)

    # 1. Clipped audio
    sig_clip = np.clip(2.0 * np.sin(2 * np.pi * 440 * t), -1.0, 1.0)
    dur, peak, clip_frac, _sil_ratio = compute_acoustic_metrics(sig_clip, sr)
    assert dur == 1.0
    assert peak >= 0.999
    assert clip_frac is not None and clip_frac > 0.01

    # 2. Mostly silent audio (> 0.85 silence ratio)
    sig_sil = np.zeros(sr * 2, dtype=np.float32)
    sig_sil[: int(0.1 * sr)] = 0.2
    _, _, _, sil_ratio2 = compute_acoustic_metrics(sig_sil, sr)
    assert sil_ratio2 is not None and sil_ratio2 > 0.85

    # 3. Missing/empty file -> stores None (NULL) honestly for uncomputable metrics
    rep_missing = evaluate_segment(
        audio_path=tmp_path / "nonexistent.wav",
        src_duration_s=2.0,
        tgt_text="नमस्ते",
        eval_asr=None,
        target_lang="hi",
    )
    assert rep_missing.empty_audio is True
    assert rep_missing.cer is None
    assert rep_missing.clipping_fraction is None
    assert "acoustic" in rep_missing.flags
    observe(clipped_clip_fraction=round(clip_frac, 4), silent_silence_ratio=round(sil_ratio2, 4), missing_file_empty_audio=rep_missing.empty_audio, missing_file_cer=rep_missing.cer)


def test_T14_evaluate_segment_flags_content_timing_acoustic_translation(tmp_path: Path, observe) -> None:
    """R5 unit: evaluate_segment flags content (D1 CER), timing (D2 ratio), acoustic (D3), and translation (D4)."""
    sr = 16000
    bad_wav = tmp_path / "bad_tts.wav"
    # 5.0s vs 1.5s source -> ratio = 3.33 (> 2.20), and all 1.0s -> clipped
    sig = np.ones(sr * 5, dtype=np.float32)
    sf.write(bad_wav, sig, sr, subtype="FLOAT")

    rep = evaluate_segment(
        audio_path=bad_wav,
        src_duration_s=1.5,
        tgt_text="नमस्ते दुनिया",
        eval_asr=StubHeldoutASR(["असंबंधित गलत पाठ"]),
        target_lang="hi",
        src_text="Hello world",
        back_translated_text="Completely unrelated sentence",
    )
    assert "content" in rep.flags
    assert "timing" in rep.flags
    assert "acoustic" in rep.flags
    assert "translation" in rep.flags
    observe(flags=rep.flags, cer=rep.cer, duration_ratio=rep.duration_ratio, bt_chrf=rep.bt_chrf)


def test_T15_policy_decision_table_and_attempt_cap(observe) -> None:
    """R6 unit: RepairPolicy maps flags to ACCEPT, REGENERATE_TTS, RETRANSLATE, and HUMAN_REVIEW at attempt=2."""
    policy = RepairPolicy(max_attempts=2)

    clean_rep = QualityReportData(
        version=1,
        audio_path="a.wav",
        src_duration_s=2.0,
        gen_duration_s=2.0,
        cer=0.04,
        duration_ratio=1.0,
        clipping_fraction=0.0,
        silence_ratio=0.05,
        empty_audio=False,
        flags=[],
    )
    assert policy.decide(clean_rep, attempts_so_far=0).action == "ACCEPT"

    d1_rep = QualityReportData(
        version=1,
        audio_path="a.wav",
        src_duration_s=2.0,
        gen_duration_s=2.0,
        cer=0.45,
        duration_ratio=1.0,
        clipping_fraction=0.0,
        silence_ratio=0.05,
        empty_audio=False,
        flags=["content"],
    )
    assert policy.decide(d1_rep, attempts_so_far=0).action == "REGENERATE_TTS"

    d4_rep = QualityReportData(
        version=1,
        audio_path="a.wav",
        src_duration_s=2.0,
        gen_duration_s=2.0,
        cer=0.05,
        duration_ratio=1.0,
        clipping_fraction=0.0,
        silence_ratio=0.05,
        empty_audio=False,
        flags=["translation"],
    )
    assert policy.decide(d4_rep, attempts_so_far=0).action == "RETRANSLATE"
    assert policy.decide(d1_rep, attempts_so_far=2).action == "HUMAN_REVIEW"
    observe(clean=policy.decide(clean_rep, 0).action, content_attempt0=policy.decide(d1_rep, 0).action, translation_attempt0=policy.decide(d4_rep, 0).action, content_attempt2=policy.decide(d1_rep, 2).action)


def test_T16_repair_engine_commits_improvement_and_versions_audio(tmp_path: Path, observe) -> None:
    """R6/R11 unit: RepairEngine commits candidate when flags decrease and preserves v1.wav + v2.wav."""
    sr = 16000
    src_wav = tmp_path / "src.wav"
    v1_wav = tmp_path / "seg_000_v1.wav"
    t = np.linspace(0, 2.0, sr * 2, endpoint=False, dtype=np.float32)
    sf.write(src_wav, 0.2 * np.sin(2 * np.pi * 220 * t), sr, subtype="PCM_16")
    sf.write(v1_wav, 0.2 * np.sin(2 * np.pi * 220 * t), sr, subtype="PCM_16")

    def _tts_fn(text: str, lang: str, prompt: str, out_wav: str, seed: int) -> None:
        sf.write(out_wav, 0.25 * np.sin(2 * np.pi * 240 * t), sr, subtype="PCM_16")

    eval_asr = StubHeldoutASR(["ग़लत अजीब शब्द", "नमस्ते दुनिया"])
    engine = RepairEngine(eval_asr=eval_asr, tts_fn=_tts_fn)
    init_rep = engine.evaluate(v1_wav, 2.0, "नमस्ते दुनिया", "hi", version=1)
    assert "content" in init_rep.flags

    active_ver, active_wav, status, final_rep, _all_reps, actions = engine.run_segment_repair(
        segment_idx=0,
        src_text="Hello world",
        tgt_text="नमस्ते दुनिया",
        target_lang="hi",
        src_wav_path=str(src_wav),
        src_duration_s=2.0,
        segments_dir=tmp_path,
        initial_report=init_rep,
        initial_version=1,
    )
    assert active_ver == 2
    assert status == "REPAIRED"
    assert not final_rep.flags
    assert v1_wav.exists() and Path(active_wav).exists()
    assert Path(active_wav).name == "seg_000_v2.wav"
    assert len(actions) == 1 and actions[0].accepted is True
    observe(active_version=active_ver, status=status, v1_cer=init_rep.cer, v2_cer=final_rep.cer, accepted=actions[0].accepted, files=sorted(p.name for p in tmp_path.glob("seg_000_v*.wav")))


def test_T17_repair_engine_rolls_back_when_candidate_fails_to_improve(tmp_path: Path, observe) -> None:
    """R6/R11 negative: RepairEngine rejects candidates that do not reduce flags and escalates to HUMAN_REVIEW."""
    sr = 16000
    src_wav = tmp_path / "src.wav"
    v1_wav = tmp_path / "seg_000_v1.wav"
    t = np.linspace(0, 2.0, sr * 2, endpoint=False, dtype=np.float32)
    sf.write(src_wav, 0.2 * np.sin(2 * np.pi * 220 * t), sr, subtype="PCM_16")
    sf.write(v1_wav, 0.2 * np.sin(2 * np.pi * 220 * t), sr, subtype="PCM_16")

    def _tts_fn(text: str, lang: str, prompt: str, out_wav: str, seed: int) -> None:
        sf.write(out_wav, np.ones_like(t), sr, subtype="FLOAT")

    eval_asr = StubHeldoutASR(["ग़लत पाठ एक", "और भी खराब पाठ दो", "बिल्कुल गलत तीन"])
    engine = RepairEngine(eval_asr=eval_asr, tts_fn=_tts_fn)
    init_rep = engine.evaluate(v1_wav, 2.0, "नमस्ते दुनिया", "hi", version=1)

    active_ver, active_wav, status, _, _, actions = engine.run_segment_repair(
        segment_idx=0,
        src_text="Hello world",
        tgt_text="नमस्ते दुनिया",
        target_lang="hi",
        src_wav_path=str(src_wav),
        src_duration_s=2.0,
        segments_dir=tmp_path,
        initial_report=init_rep,
        initial_version=1,
    )
    assert active_ver == 1
    assert active_wav == str(v1_wav)
    assert status == "HUMAN_REVIEW"
    assert actions[-1].action == "HUMAN_REVIEW"
    assert all(not a.accepted for a in actions)
    observe(active_version=active_ver, status=status, actions=[(a.action, a.accepted, a.after_metrics.get("cer")) for a in actions], files=sorted(p.name for p in tmp_path.glob("seg_000_v*.wav")))


def test_T18_config_driven_model_registry_reads_yaml(observe) -> None:
    """R12 unit: ModelRegistry loads config/models.yaml and respects provider overrides without code edits."""
    reg = ModelRegistry(tts_override="mms_tts")
    assert reg.cfg["asr"]["repo"] == "mlx-community/whisper-large-v3-turbo"
    assert reg.cfg["mt"]["model_id"] == "facebook/nllb-200-distilled-600M"
    assert reg.tts_override == "mms_tts"
    observe(asr_repo=reg.cfg["asr"]["repo"], mt_model_id=reg.cfg["mt"]["model_id"], tts_override=reg.tts_override)
    reg.close()
