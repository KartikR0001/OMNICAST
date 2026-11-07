"""E0 model pilot (PHASE0_VERDICT.md §5.3) on FLEURS *validation* only.

Pipeline per sentence: source en audio -> Whisper(MLX) ASR -> NLLB MT (en->tgt) ->
Chatterbox TTS cloning the source speaker -> held-out MMS ASR on the TTS audio.

Measured (never estimated): per-call wall-clock seconds, RTF, peak RSS of main and TTS worker,
WER of both ASRs vs gold en transcript, chrF of MT vs gold FLEURS target text, CER of the TTS
audio (via held-out MMS) vs the text that was synthesised, duration ratio target/source.

Usage: uv run python experiments/pilot/e0_pilot.py [--n 30] [--langs hi fr de es]
"""
from __future__ import annotations

import argparse
import io
import json
import random
import sys
import threading
import time
from pathlib import Path

import numpy as np
import psutil
import pyarrow.parquet as pq
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from experiments.runlog import new_run, peak_rss_bytes  # noqa: E402
from orchestration.quality.text_metrics import cer, wer  # noqa: E402

REV = "70bb2e84b976b7e960aa89f1c648e09c59f894dd"
BASE = ROOT / "data/raw/fleurs" / REV / "parquet-data"
CODES = {"hi": "hi_in", "fr": "fr_fr", "de": "de_de", "es": "es_419"}


class ProcPeak:
    """Sample a process's RSS every 0.5 s to record its peak (TTS worker runs out-of-process)."""

    def __init__(self, pid: int):
        self.p, self.peak, self._stop = psutil.Process(pid), 0, False
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while not self._stop:
            try:
                self.peak = max(self.peak, self.p.memory_info().rss)
            except psutil.Error:
                return
            time.sleep(0.5)

    def stop(self):
        self._stop = True
        return self.peak


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--langs", nargs="+", default=["hi", "fr", "de", "es"])
    ap.add_argument("--seed", type=int, default=20261107)
    ap.add_argument("--tts-device", default="mps")
    a = ap.parse_args()

    en_rows = pq.read_table(BASE / "en_us/validation-00000-of-00001.parquet").to_pylist()
    tgt_text = {l: {r["id"]: r["raw_transcription"] for r in pq.read_table(
        BASE / f"{CODES[l]}/validation-00000-of-00001.parquet", columns=["id", "raw_transcription"]).to_pylist()}
        for l in a.langs}
    first = {}
    for r in en_rows:  # one recording per sentence: first occurrence in file order
        first.setdefault(r["id"], r)
    eligible = sorted(i for i in first if all(i in tgt_text[l] for l in a.langs))
    ids = sorted(random.Random(a.seed).sample(eligible, min(a.n, len(eligible))))

    cfg = {"experiment": "E0_model_pilot", "label": "PILOT — dev split, not a result",
           "split": "FLEURS validation (dev)", "fleurs_revision": REV,
           "n_sentences": len(ids), "eligible_sentences": len(eligible), "sample_seed": a.seed, "flores_ids": ids,
           "langs": a.langs, "asr_inloop": "mlx-community/whisper-large-v3-turbo", "asr_heldout": "facebook/mms-1b-all",
           "mt": "facebook/nllb-200-distilled-600M (beam 4)", "tts": "chatterbox multilingual, prompt=source clip, seed=0",
           "tts_device": a.tts_device, "text_normalisation": "orchestration/quality/text_metrics.py"}
    run = new_run("E0_pilot", cfg)
    audio_dir = run / "audio"; audio_dir.mkdir()
    print("run", run, flush=True)

    from ai.asr.mms_ctc import MMSCTC
    from ai.asr.whisper_mlx import WhisperMLX
    from ai.translation.nllb import NLLB
    from ai.tts.chatterbox_client import ChatterboxTTS
    import librosa
    import sacrebleu

    asr, mt, mms = WhisperMLX(), NLLB(), MMSCTC()
    tts = ChatterboxTTS(a.tts_device)
    wpeak = ProcPeak(tts.proc.pid)
    rows = []
    out = open(run / "rows.jsonl", "w")
    for k, fid in enumerate(ids):
        r = first[fid]
        x, sr = sf.read(io.BytesIO(r["audio"]["bytes"]), dtype="float32")
        src_wav = audio_dir / f"{fid}_src.wav"; sf.write(src_wav, x, sr)
        src_dur = len(x) / sr
        a1 = asr.transcribe(x, language="en")
        m1 = mms.transcribe(x, "en")
        base = {"flores_id": fid, "src_dur": src_dur, "gold_en": r["raw_transcription"],
                "asr": a1.output, "asr_s": a1.seconds, "asr_wer": wer(r["raw_transcription"], a1.output),
                "asr_avg_logprob": a1.extra["avg_logprob"], "asr_no_speech_prob": a1.extra["no_speech_prob"],
                "mms_en": m1.output, "mms_en_wer": wer(r["raw_transcription"], m1.output)}
        for l in a.langs:
            row = dict(base, lang=l, gold_tgt=tgt_text[l][fid])
            t = mt.translate(a1.output, "en", l)
            row.update(mt=t.output, mt_s=t.seconds, mt_seqscore=t.extra["sequence_score"],
                       mt_chrf=sacrebleu.sentence_chrf(t.output, [tgt_text[l][fid]]).score)
            out_wav = audio_dir / f"{fid}_{l}.wav"
            try:
                g = tts.synthesize(t.output, l, str(src_wav), str(out_wav), seed=0)
                y, _ = librosa.load(out_wav, sr=16000)
                h = mms.transcribe(y, l)
                w = asr.transcribe(y, language=l)
                row.update(tts_ok=True, tts_s=g.seconds, tts_audio_s=g.extra["audio_seconds"],
                           tts_steps=g.extra.get("tts_steps"),
                           tts_rtf=g.seconds / g.extra["audio_seconds"], dur_ratio=g.extra["audio_seconds"] / src_dur,
                           heldout_asr_on_tts=h.output, tts_cer_heldout=cer(t.output, h.output),
                           inloop_asr_on_tts=w.output, tts_cer_inloop=cer(t.output, w.output))
            except Exception as e:  # noqa: BLE001 — failures are data, recorded as such
                row.update(tts_ok=False, tts_error=f"{type(e).__name__}: {e}")
            rows.append(row)
            out.write(json.dumps(row, ensure_ascii=False) + "\n"); out.flush()
        print(f"[{k + 1}/{len(ids)}] id={fid} done", flush=True)
    tts.close()
    worker_peak = wpeak.stop()

    import statistics as st

    def agg(vals):
        v = [x for x in vals if x is not None]
        return {"n": len(v), "mean": st.mean(v) if v else None, "median": st.median(v) if v else None,
                "max": max(v) if v else None}

    summary = {"run_id": run.name, "label": "PILOT — dev split, not a result",
               "n_rows": len(rows), "n_sentences": len(ids), "langs": a.langs,
               "main_peak_rss_gb": peak_rss_bytes() / 1e9,
               "tts_worker_peak_rss_gb": worker_peak / 1e9, "tts_load_seconds": tts.load_seconds,
               "asr_wer_whisper": agg([r["asr_wer"] for r in rows if r["lang"] == a.langs[0]]),
               "asr_wer_mms": agg([r["mms_en_wer"] for r in rows if r["lang"] == a.langs[0]]),
               "per_lang": {}}
    for l in a.langs:
        R = [r for r in rows if r["lang"] == l]
        ok = [r for r in R if r.get("tts_ok")]
        summary["per_lang"][l] = {
            "tts_failures": len(R) - len(ok),
            "mt_corpus_chrf": sacrebleu.corpus_chrf([r["mt"] for r in R], [[r["gold_tgt"] for r in R]]).score,
            "tts_rtf": agg([r["tts_rtf"] for r in ok]), "tts_seconds": agg([r["tts_s"] for r in ok]),
            "tts_steps": agg([r.get("tts_steps") for r in ok]),
            "dur_ratio": agg([r["dur_ratio"] for r in ok]),
            "tts_cer_heldout": agg([r["tts_cer_heldout"] for r in ok]),
            "tts_cer_inloop": agg([r["tts_cer_inloop"] for r in ok]),
            "mt_seconds": agg([r["mt_s"] for r in R]),
        }
    summary_json = json.dumps(summary, indent=2, ensure_ascii=False)
    (run / "summary.json").write_text(summary_json)
    (run / "metrics.json").write_text(summary_json)
    (ROOT / "experiments/results/metrics.json").write_text(summary_json)
    print(json.dumps(summary, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
