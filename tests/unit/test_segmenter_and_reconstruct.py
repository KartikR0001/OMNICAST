"""Unit tests for pipeline.segmenter and pipeline.reconstruct (R2, R4, R8)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf

from pipeline.reconstruct import (
    ReconstructedSegment,
    format_srt_timestamp,
    reconstruct_timeline,
    write_srt,
)
from pipeline.segmenter import (
    TranscriptSegment,
    cut_and_merge_windows,
    normalize_segment_boundaries,
)


def test_T10_segment_boundary_normalization_monotonic_and_clamped(observe) -> None:
    """R2 boundary: normalize_segment_boundaries clamps to [0, total_duration_s], drops empty/negative, and subdivides >30s."""
    raw = [
        {"start": -0.5, "end": 2.0, "text": "Hello"},
        {"start": 1.8, "end": 4.2, "text": "world."},  # overlapping start -> clamped to 2.0
        {"start": 5.0, "end": 4.5, "text": "   "},  # empty text -> dropped
        {
            "start": 5.0,
            "end": 45.0,
            "text": "One two three four five six seven eight nine ten eleven twelve thirteen fourteen.",
        },
    ]
    normed = normalize_segment_boundaries(raw, total_duration_s=42.0, max_seg_s=15.0)
    assert len(normed) >= 4
    assert isinstance(normed[0], TranscriptSegment)
    assert normed[0].start_s == 0.0
    assert normed[0].end_s == 2.0
    assert normed[1].start_s == 2.0
    assert normed[1].end_s == 4.2
    prev_end = 0.0
    for seg in normed:
        assert prev_end <= seg.start_s < seg.end_s <= 42.0
        assert seg.duration_s <= 15.01
        prev_end = seg.end_s
    observe(boundaries=[(round(x.start_s, 3), round(x.end_s, 3)) for x in normed])


def test_T11_cut_and_merge_windows_splits_long_audio_at_min_energy(observe) -> None:
    """R2 unit: cut_and_merge_windows splits >28s audio at low-energy pause points."""
    sr = 16000
    # 40s audio with a silent pause around 20s
    audio = 0.2 * np.ones(sr * 40, dtype=np.float32)
    audio[sr * 19 : sr * 21] = 0.0
    windows = cut_and_merge_windows(audio, sr=sr, max_window_s=28.0)
    assert len(windows) == 2
    assert 18.5 <= windows[0][1] <= 21.5
    assert windows[0][0] == 0.0
    assert windows[-1][1] == 40.0
    observe(windows=[(round(a, 3), round(b, 3)) for a, b in windows])


def test_T12_reconstruct_timeline_monotonic_srt_and_valid_wav(tmp_path: Path, observe) -> None:
    """R4/R8 unit: reconstruct_timeline and write_srt produce 16kHz WAV and UTF-8 SRT with monotonic timestamps."""
    sr = 16000
    seg0_wav = tmp_path / "seg0.wav"
    seg1_wav = tmp_path / "seg1.wav"
    t0 = np.linspace(0, 1.5, int(1.5 * sr), endpoint=False, dtype=np.float32)
    t1 = np.linspace(0, 2.0, int(2.0 * sr), endpoint=False, dtype=np.float32)
    sf.write(seg0_wav, 0.25 * np.sin(2 * np.pi * 300 * t0), sr, subtype="PCM_16")
    sf.write(seg1_wav, 0.25 * np.sin(2 * np.pi * 400 * t1), sr, subtype="PCM_16")

    segments = [
        {
            "idx": 0,
            "start_s": 0.0,
            "end_s": 1.5,
            "src_text": "First segment.",
            "tgt_text": "पहला खंड।",
            "audio_path": str(seg0_wav),
        },
        {
            "idx": 1,
            "start_s": 2.0,
            "end_s": 4.0,
            "src_text": "Second segment.",
            "tgt_text": "दूसरा खंड।",
            "audio_path": str(seg1_wav),
        },
    ]
    out_wav = tmp_path / "export.wav"
    out_srt = tmp_path / "export.srt"
    total_dur, placed = reconstruct_timeline(segments, out_wav, target_sr=16000)
    write_srt(placed, out_srt)

    assert out_wav.exists() and out_wav.stat().st_size > 0
    assert out_srt.exists() and out_srt.stat().st_size > 0
    assert total_dur >= 3.5
    assert len(placed) == 2
    assert isinstance(placed[0], ReconstructedSegment)
    assert placed[0].out_start_s < placed[0].out_end_s <= placed[1].out_start_s < placed[1].out_end_s

    srt_text = out_srt.read_text(encoding="utf-8")
    assert "पहला खंड।" in srt_text
    assert "दूसरा खंड।" in srt_text
    assert "-->" in srt_text
    assert format_srt_timestamp(3661.25) == "01:01:01,250"
    observe(total_duration_s=round(total_dur, 3), n_cues=len(placed), cue_spans=[(round(x.out_start_s, 3), round(x.out_end_s, 3)) for x in placed])
