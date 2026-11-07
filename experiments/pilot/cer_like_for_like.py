"""PILOT — dev split, not a result. Like-for-like TTS round-trip CER (audit finding F-07).

Replaces the invalid "French in-loop CER 28.82% -> 5.92%" comparison, which set E0's Whisper round-trip CER
(Chatterbox, n=8) against Phase-1's MMS-CTC CER (MMS-TTS, n=20).

Here BOTH systems are scored by the SAME held-out evaluator (MMS-CTC, facebook/mms-1b-all) on the SAME
FLEURS en_us validation clips (the 8 E0 sentences), against each system's own TTS input text:
  * Chatterbox: E0 audio  experiments/results/20261107T083326Z_E0_pilot/audio/<id>_<lang>.wav, reference = E0 `mt`
  * MMS-TTS:    Phase-1 v1 audio storage/segments/fleurs_val_<id>_<lang>/seg_*_v1.wav, reference = segments.tgt_text
CER is clip-level (segments concatenated in order). The two systems' input texts come from separate NLLB runs
and may differ; this is reported per row.
"""
from __future__ import annotations

import json
import sqlite3
import statistics
import sys
from pathlib import Path

import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from ai.asr.mms_ctc import MMSCTC
from experiments.runlog import new_run
from orchestration.quality.text_metrics import cer

E0 = ROOT / "experiments/results/20261107T083326Z_E0_pilot"
DB = ROOT / "storage/omnicast.db"
LANGS = ("hi", "fr")


def _audio_16k(path: Path):
    import librosa

    x, sr = sf.read(path, dtype="float32", always_2d=False)
    if x.ndim > 1:
        x = x.mean(axis=1)
    return librosa.resample(x, orig_sr=sr, target_sr=16000) if sr != 16000 else x


def main() -> None:
    e0_rows = [json.loads(line) for line in (E0 / "rows.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    ids = sorted({r["flores_id"] for r in e0_rows})
    cfg = {"label": "PILOT — dev split, not a result", "split": "FLEURS en_us validation", "flores_ids": ids,
           "langs": list(LANGS), "evaluator": "facebook/mms-1b-all (MMSCTC)", "e0_run": E0.name,
           "phase1_db": str(DB.relative_to(ROOT)), "phase1_version": "v1 (pre-repair)"}
    run = new_run("cer_like_for_like", cfg)
    ev = MMSCTC(device="cpu")
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    rows = []
    for lang in LANGS:
        for fid in ids:
            e0 = next(r for r in e0_rows if r["flores_id"] == fid and r["lang"] == lang)
            cb_wav = E0 / "audio" / f"{fid}_{lang}.wav"
            cb_hyp = ev.transcribe(_audio_16k(cb_wav), lang).output
            segs = con.execute("SELECT idx, tgt_text FROM segments WHERE project_id = ? ORDER BY idx",
                               (f"fleurs_val_{fid}_{lang}",)).fetchall()
            mms_ref, mms_hyp = [], []
            for sg in segs:
                wav = ROOT / f"storage/segments/fleurs_val_{fid}_{lang}/seg_{int(sg['idx']):03d}_v1.wav"
                mms_ref.append(sg["tgt_text"])
                mms_hyp.append(ev.transcribe(_audio_16k(wav), lang).output)
            rows.append({
                "flores_id": fid, "lang": lang,
                "chatterbox_cer": cer(e0["mt"], cb_hyp), "chatterbox_ref": e0["mt"], "chatterbox_hyp": cb_hyp,
                "chatterbox_cer_stored_in_e0": e0.get("tts_cer_heldout"),
                "mms_tts_cer": cer(" ".join(mms_ref), " ".join(mms_hyp)), "mms_tts_ref": " ".join(mms_ref),
                "mms_tts_hyp": " ".join(mms_hyp), "mms_tts_n_segments": len(segs),
                "same_input_text": e0["mt"].strip() == " ".join(mms_ref).strip(),
            })
    with (run / "rows.jsonl").open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    metrics = {"label": cfg["label"], "evaluator": cfg["evaluator"], "per_lang": {}}
    for lang in LANGS:
        rl = [r for r in rows if r["lang"] == lang]
        cb = [r["chatterbox_cer"] for r in rl if r["chatterbox_cer"] is not None]
        mm = [r["mms_tts_cer"] for r in rl if r["mms_tts_cer"] is not None]
        metrics["per_lang"][lang] = {
            "n": len(rl),
            "chatterbox_cer_mean": round(statistics.mean(cb), 4), "chatterbox_cer_median": round(statistics.median(cb), 4),
            "mms_tts_cer_mean": round(statistics.mean(mm), 4), "mms_tts_cer_median": round(statistics.median(mm), 4),
            "n_same_input_text": sum(r["same_input_text"] for r in rl),
        }
    (run / "metrics.json").write_text(json.dumps(metrics, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(run.relative_to(ROOT))
    print(json.dumps(metrics, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
