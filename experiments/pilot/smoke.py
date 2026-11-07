"""Smoke test: run each component once on one real FLEURS en_us validation clip (hi target)."""
import io, json, sys, time
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from orchestration.quality.text_metrics import wer, cer  # noqa: E402

REV = "70bb2e84b976b7e960aa89f1c648e09c59f894dd"
base = ROOT / "data/raw/fleurs" / REV / "parquet-data"
en = pq.read_table(base / "en_us/validation-00000-of-00001.parquet").slice(0, 1).to_pylist()[0]
hi = {r["id"]: r["raw_transcription"] for r in pq.read_table(base / "hi_in/validation-00000-of-00001.parquet", columns=["id", "raw_transcription"]).to_pylist()}
x, sr = sf.read(io.BytesIO(en["audio"]["bytes"]), dtype="float32")
out = ROOT / "logs/smoke"; out.mkdir(parents=True, exist_ok=True)
src_wav = out / "src.wav"; sf.write(src_wav, x, sr)
rep = {"flores_id": en["id"], "gold_en": en["raw_transcription"], "gold_hi": hi.get(en["id"])}

from ai.asr.whisper_mlx import WhisperMLX
r = WhisperMLX().transcribe(x, language="en"); rep["asr"] = r.output; rep["asr_s"] = r.seconds; rep["asr_wer"] = wer(en["raw_transcription"], r.output)
from ai.translation.nllb import NLLB
m = NLLB().translate(r.output, "en", "hi"); rep["mt"] = m.output; rep["mt_s"] = m.seconds
from ai.tts.chatterbox_client import ChatterboxTTS
tts = ChatterboxTTS("mps"); rep["tts_load_s"] = tts.load_seconds
t = tts.synthesize(m.output, "hi", str(src_wav), str(out / "tts_hi.wav"), seed=0); tts.close()
rep["tts_s"] = t.seconds; rep["tts_audio_s"] = t.extra["audio_seconds"]; rep["tts_sr"] = t.extra["sample_rate"]
import librosa
y, _ = librosa.load(out / "tts_hi.wav", sr=16000)
from ai.asr.mms_ctc import MMSCTC
mms = MMSCTC()
h = mms.transcribe(y, "hi"); rep["mms_on_tts"] = h.output; rep["tts_cer_vs_mt"] = cer(m.output, h.output)
h2 = mms.transcribe(x, "en"); rep["mms_on_src"] = h2.output; rep["mms_src_wer"] = wer(en["raw_transcription"], h2.output)
print(json.dumps(rep, ensure_ascii=False, indent=1))
