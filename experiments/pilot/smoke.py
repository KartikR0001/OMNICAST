"""Smoke test (Task A4): run each component once on one real FLEURS en_us validation clip (hi target).

Records wall-clock time per stage, peak RSS of main and TTS worker, actual TTS steps, and
round-trip CER in an immutable run directory under experiments/results/ as well as logs/smoke/.
"""
import io
import json
import shutil
import sys
import threading
import time
from pathlib import Path

import psutil
import pyarrow.parquet as pq
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from experiments.runlog import new_run, peak_rss_bytes  # noqa: E402
from orchestration.quality.text_metrics import cer, wer  # noqa: E402


class ProcPeak:
    def __init__(self, pid: int):
        self.p, self.peak, self._stop = psutil.Process(pid), 0, False
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while not self._stop:
            try:
                self.peak = max(self.peak, self.p.memory_info().rss)
            except psutil.Error:
                return
            time.sleep(0.25)

    def stop(self) -> int:
        self._stop = True
        return self.peak


def main() -> int:
    rev = "70bb2e84b976b7e960aa89f1c648e09c59f894dd"
    base = ROOT / "data/raw/fleurs" / rev / "parquet-data"
    en = pq.read_table(base / "en_us/validation-00000-of-00001.parquet").slice(0, 1).to_pylist()[0]
    hi = {r["id"]: r["raw_transcription"] for r in pq.read_table(
        base / "hi_in/validation-00000-of-00001.parquet", columns=["id", "raw_transcription"]).to_pylist()}
    x, sr = sf.read(io.BytesIO(en["audio"]["bytes"]), dtype="float32")
    src_dur = len(x) / sr

    cfg = {
        "experiment": "A4_smoke_test",
        "label": "PILOT — dev split, not a result",
        "dataset": f"google/fleurs@{rev}",
        "split": "validation",
        "flores_id": en["id"],
        "src_lang": "en_us",
        "tgt_lang": "hi_in",
    }
    run_dir = new_run("A4_smoke", cfg)
    out = ROOT / "logs/smoke"
    out.mkdir(parents=True, exist_ok=True)
    src_wav = out / "src.wav"
    sf.write(src_wav, x, sr)
    shutil.copy2(src_wav, run_dir / "src.wav")

    rep = {
        "run_id": run_dir.name,
        "label": "PILOT — dev split, not a result",
        "flores_id": en["id"],
        "src_duration_s": src_dur,
        "gold_en": en["raw_transcription"],
        "gold_hi": hi.get(en["id"]),
    }

    from ai.asr.whisper_mlx import WhisperMLX
    r = WhisperMLX().transcribe(x, language="en")
    rep["asr"] = r.output
    rep["asr_s"] = r.seconds
    rep["asr_rtf"] = r.seconds / src_dur
    rep["asr_wer"] = wer(en["raw_transcription"], r.output)

    from ai.translation.nllb import NLLB
    m = NLLB().translate(r.output, "en", "hi")
    rep["mt"] = m.output
    rep["mt_s"] = m.seconds

    from ai.tts.chatterbox_client import ChatterboxTTS
    tts = ChatterboxTTS("mps")
    wpeak = ProcPeak(tts.proc.pid)
    rep["tts_load_s"] = tts.load_seconds
    tts_wav = out / "tts_hi.wav"
    t = tts.synthesize(m.output, "hi", str(src_wav), str(tts_wav), seed=0)
    worker_peak = wpeak.stop()
    tts.close()
    shutil.copy2(tts_wav, run_dir / "tts_hi.wav")

    rep["tts_s"] = t.seconds
    rep["tts_audio_s"] = t.extra["audio_seconds"]
    rep["tts_rtf"] = t.seconds / t.extra["audio_seconds"]
    rep["tts_sr"] = t.extra["sample_rate"]
    rep["tts_steps"] = t.extra.get("tts_steps")
    rep["tts_worker_peak_rss_gb"] = worker_peak / 1e9

    import librosa
    y, _ = librosa.load(tts_wav, sr=16000)
    from ai.asr.mms_ctc import MMSCTC
    mms = MMSCTC()
    h = mms.transcribe(y, "hi")
    rep["mms_on_tts"] = h.output
    rep["mms_tts_s"] = h.seconds
    rep["tts_cer_vs_mt"] = cer(m.output, h.output)

    h2 = mms.transcribe(x, "en")
    rep["mms_on_src"] = h2.output
    rep["mms_src_s"] = h2.seconds
    rep["mms_src_wer"] = wer(en["raw_transcription"], h2.output)
    rep["main_peak_rss_gb"] = peak_rss_bytes() / 1e9

    (run_dir / "summary.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2))
    (out / "summary.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2))
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
