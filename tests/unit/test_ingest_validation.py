"""Unit, negative, and boundary tests for pipeline.ingest (R1, R9, R11, R12)."""

from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from pipeline.ingest import (
    MAX_BYTES,
    MAX_DURATION_S,
    MediaValidationError,
    _tool_path,
    decode_to_16k_mono,
    ingest_file,
    validate_media,
)


def _make_sine_wav(path: Path, sr: int = 16000, duration_s: float = 1.5, channels: int = 1) -> Path:
    t = np.linspace(0, duration_s, int(sr * duration_s), endpoint=False, dtype=np.float32)
    sig = 0.3 * np.sin(2 * np.pi * 440.0 * t)
    if channels == 2:
        sig = np.column_stack([sig, sig])
    sf.write(path, sig, sr, subtype="PCM_16")
    return path


def _transcode(src: Path, dst: Path, extra_args: list[str] | None = None) -> Path:
    cmd = [_tool_path("ffmpeg"), "-nostdin", "-y", "-v", "error", "-i", str(src)]
    if extra_args:
        cmd.extend(extra_args)
    cmd.append(str(dst))
    subprocess.run(cmd, check=True)
    return dst


def test_T01_valid_wav_mp3_flac_m4a(tmp_path: Path, observe) -> None:
    """R1 positive: validate_media accepts valid WAV, MP3, FLAC, and M4A files."""
    wav = _make_sine_wav(tmp_path / "sample.wav", sr=16000, duration_s=1.2)
    mp3 = _transcode(wav, tmp_path / "sample.mp3")
    flac = _transcode(wav, tmp_path / "sample.flac")
    m4a = _transcode(wav, tmp_path / "sample.m4a", ["-c:a", "aac"])

    for media in (wav, mp3, flac, m4a):
        meta = validate_media(media)
        assert meta.duration_s > 0.8
        assert meta.channels == 1
        assert meta.size_bytes > 0
        assert len(meta.sha256) == 64
    observe(**{m.suffix.lstrip("."): {"codec": validate_media(m).codec_name, "duration_s": round(validate_media(m).duration_s, 3)} for m in (wav, mp3, flac, m4a)})


def test_T02_stereo_8khz_and_48khz_decoded_to_16k_mono(tmp_path: Path, observe) -> None:
    """R1 positive: stereo, 8 kHz, and 48 kHz inputs decode cleanly to 16 kHz mono WAV."""
    wav_stereo_48k = _make_sine_wav(tmp_path / "stereo48k.wav", sr=48000, duration_s=1.0, channels=2)
    wav_mono_8k = _make_sine_wav(tmp_path / "mono8k.wav", sr=8000, duration_s=1.0, channels=1)

    out_48 = tmp_path / "norm_48.wav"
    out_8 = tmp_path / "norm_8.wav"
    arr_48, sr_48 = decode_to_16k_mono(wav_stereo_48k, out_48)
    arr_8, sr_8 = decode_to_16k_mono(wav_mono_8k, out_8)

    assert sr_48 == 16000 and sr_8 == 16000
    assert arr_48.ndim == 1 and arr_8.ndim == 1
    for out_path in (out_48, out_8):
        info = sf.info(out_path)
        assert info.samplerate == 16000
        assert info.channels == 1
        assert abs(info.duration - 1.0) < 0.08
    observe(out_sample_rate=[sf.info(out_48).samplerate, sf.info(out_8).samplerate],
            out_channels=[sf.info(out_48).channels, sf.info(out_8).channels])


def test_T03_negative_zero_byte_file_rejected(tmp_path: Path, observe) -> None:
    """R1/R9 negative: 0-byte file is rejected with EMPTY_FILE (HTTP 400)."""
    empty_wav = tmp_path / "empty.wav"
    empty_wav.write_bytes(b"")

    with pytest.raises(MediaValidationError) as exc_info:
        validate_media(empty_wav)
    assert exc_info.value.code == "EMPTY_FILE"
    assert exc_info.value.http_status == 400
    observe(error_code=exc_info.value.code, http_status=exc_info.value.http_status)


def test_T04_negative_txt_renamed_to_wav_rejected(tmp_path: Path, observe) -> None:
    """R1/R9 negative: plain text file renamed to .wav is caught by magic-byte check (HTTP 415)."""
    fake_wav = tmp_path / "spoofed.wav"
    fake_wav.write_text("This is a plain text file pretending to be a RIFF WAVE file.\n", encoding="utf-8")

    with pytest.raises(MediaValidationError) as exc_info:
        validate_media(fake_wav)
    assert exc_info.value.code == "INVALID_SIGNATURE"
    assert exc_info.value.http_status == 415
    observe(error_code=exc_info.value.code, http_status=exc_info.value.http_status)


def test_T05_negative_truncated_corrupt_mp3_rejected(tmp_path: Path, observe) -> None:
    """R1/R9 negative: corrupt/truncated MP3 header with no decodable frames is rejected."""
    corrupt_mp3 = tmp_path / "truncated.mp3"
    corrupt_mp3.write_bytes(b"ID3\x04\x00\x00\x00\x00\x00\x10" + b"\x00" * 32)

    with pytest.raises(MediaValidationError) as exc_info:
        validate_media(corrupt_mp3)
    assert exc_info.value.code in ("CORRUPT_MEDIA", "NO_AUDIO_STREAM", "CORRUPT_STREAM", "EMPTY_AUDIO")
    observe(error_code=exc_info.value.code, http_status=exc_info.value.http_status)


def test_T06_negative_unsupported_extension_rejected(tmp_path: Path, observe) -> None:
    """R1/R9 negative: unsupported extension (.exe) is rejected with HTTP 415."""
    bad_ext = tmp_path / "script.exe"
    bad_ext.write_bytes(b"MZ\x90\x00\x03\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00")

    with pytest.raises(MediaValidationError) as exc_info:
        validate_media(bad_ext)
    assert exc_info.value.code == "UNSUPPORTED_FORMAT"
    assert exc_info.value.http_status == 415
    observe(error_code=exc_info.value.code, http_status=exc_info.value.http_status)


def test_T07_boundary_201mb_file_rejected(tmp_path: Path, observe) -> None:
    """R1/R9 boundary: 201 MB file (> 200 MB limit) is rejected with FILE_TOO_LARGE (HTTP 413)."""
    huge_wav = tmp_path / "oversized_201mb.wav"
    with huge_wav.open("wb") as f:
        f.write(b"RIFF\x00\x00\x00\x00WAVEfmt ")
        f.seek(201 * 1024 * 1024 - 1)
        f.write(b"\x00")

    assert huge_wav.stat().st_size > MAX_BYTES
    with pytest.raises(MediaValidationError) as exc_info:
        validate_media(huge_wav)
    assert exc_info.value.code == "FILE_TOO_LARGE"
    assert exc_info.value.http_status == 413
    observe(error_code=exc_info.value.code, http_status=exc_info.value.http_status)


def test_T08_boundary_61_minute_silent_file_rejected(tmp_path: Path, observe) -> None:
    """R1/R9 boundary: 61-minute silent audio file (> 60 min limit) is rejected with DURATION_EXCEEDED."""
    long_wav = tmp_path / "silent_61min.wav"
    sr = 8000
    duration_s = 61 * 60
    with sf.SoundFile(long_wav, mode="w", samplerate=sr, channels=1, subtype="PCM_16") as f:
        chunk = np.zeros(sr * 60, dtype=np.int16)
        for _ in range(61):
            f.write(chunk)
    assert long_wav.stat().st_size < MAX_BYTES

    with pytest.raises(MediaValidationError) as exc_info:
        validate_media(long_wav)
    assert exc_info.value.code == "DURATION_EXCEEDED"
    assert duration_s > MAX_DURATION_S
    observe(error_code=exc_info.value.code, http_status=exc_info.value.http_status)


def test_T09_ingest_file_preserves_readonly_original(tmp_path: Path, observe) -> None:
    """R11 unit: ingest_file stores original with read-only permissions (0o444) and refuses overwrite."""
    src_wav = _make_sine_wav(tmp_path / "input.wav", sr=16000, duration_s=1.0)
    storage_root = tmp_path / "storage"
    _meta, orig_dest, work_wav, audio_16k = ingest_file(src_wav, storage_root, "proj001")

    assert orig_dest.exists()
    mode = stat.S_IMODE(os.stat(orig_dest).st_mode)
    assert (mode & stat.S_IWUSR) == 0
    assert work_wav.exists()
    assert len(audio_16k) == 16000

    with pytest.raises(FileExistsError):
        ingest_file(src_wav, storage_root, "proj001")
    observe(original_mode=oct(mode), second_ingest="FileExistsError", work_samples=len(audio_16k))
