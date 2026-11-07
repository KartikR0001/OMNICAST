# Measurable Engineering Improvements (`review/phase1/improvement.md`)

## Improvement (Phase-1 finish B3): the traceability guard — `scripts/review_facts.py`

- **Before:** every S0 finding of the independent audit (`audit/20261107-1544/findings.csv`: F-01, F-02, F-03) came from hand-typed content. F-01 was a bug figure rendered from typed log text. F-02 was test "actual" values that no run produced. F-03 was typed bibliographic figures and misattributed citations.
- **After:** the build reads every number in the report, slides and viva notes from an allow-listed evidence file and re-finds it there at build time. It checks every timestamp against git and fails otherwise. The count of numbers checked is written by the guard itself to `review/phase1/guard_result.json` and quoted in the report from there.
- **Proof:** `scripts/prove_guard.py` runs the guard on temporary copies of the pack. The unmodified copies pass; the same copies with one injected untraceable number fail and name it. The real files' SHA-256 is unchanged (`review/phase1/guard_proof.log`).

## Measured, not claimed: ModelRegistry caching

> **Re-measured 2026-11-07 (Phase-1 finish F2) — measured, not claimed.** The machine line and the Improvement 1 table below are SUPERSEDED (kept for the record): the machine is an Apple M3 Pro with 18 GB (`experiments/runs/20261107T150825Z_improvement/environment.json`), and the 11.32× cold-vs-warm figure compared one first-ever run, which carried one-off loading costs, with a warm run. It was not reproducible.
>
> **Caching re-measured** with `scripts/bench_improvement.py` (run `experiments/runs/20261107T150825Z_improvement/`, commit `28df55c`; PILOT, dev split, not a result). Each run is a fresh process serving two jobs on `fleurs_en_val_1548.wav` → hi. 3 runs per setting, interleaved, seeds 0–2.
>
> | Second job, wall time | median | min–max |
> |---|---|---|
> | caching off (each job loads its own models) | 14.766 s | 14.359–14.844 s |
> | caching on (one shared `ModelRegistry`) | 13.552 s | 12.794–14.748 s |
>
> Reduction: **8.2%** for the second job (3.9% for both jobs together). That is **below the 10% bar** and the ranges overlap, so caching is **not claimed** as a measurable improvement. Peak RSS medians: 5528.0 MB (off) and 5636.0 MB (on). The report and slides now lead with Improvement 2 (MMS-TTS default) and quote this run for caching.


All numbers below are measured on the same machine (Apple M4 Pro, 24 GB unified memory, macOS 26.3, Python 3.12.13) on the exact same real validation clips from `FLEURS en_us validation` (`datasets/manifests/phase1_dev.csv`). Full raw JSON records are stored in [`review/phase1/pilot_metrics.json`](file:///Users/kartik0003/Desktop/OMNICAST/review/phase1/pilot_metrics.json) and [`experiments/results/metrics.json`](file:///Users/kartik0003/Desktop/OMNICAST/experiments/results/metrics.json).

---

## Improvement 1 (SUPERSEDED — see re-measurement above) — Config-Driven `ModelRegistry` Warm Caching Across Pipeline Jobs & Repair Attempts (`R12`)

### Bottleneck Before Improvement
In a naive per-job execution model (`Cold Start`), every pipeline invocation or segment regeneration instantiates and loads model weights from disk/HuggingFace cache (`WhisperMLX` `mlx-community/whisper-large-v3-turbo`, `NLLB` `facebook/nllb-200-distilled-600M`, `MMSTTS` `facebook/mms-tts-hin` / `facebook/mms-tts-fra`, and in-loop evaluation ASR `MMSCTC` `facebook/mms-1b-all`).

### Engineering Change (`ai/registry.py`)
Implemented `ModelRegistry` (`ai/registry.py`) driven by `config/models.yaml`, which:
1. Lazily loads and caches `WhisperMLX`, `NLLB`, and `MMSCTC` in unified memory across consecutive jobs and Module-2 selective repair attempts.
2. Caches lightweight `MMSTTS` VITS checkpoints (`~145 MB` per language) in a language-keyed dictionary (`_mms_tts_by_lang`) while keeping peak process RSS at `7,549.84 MB` (`7.37 GB`, well below the `18 GB` unified memory budget).

### Before vs. After Measurement (Same Clip: `fleurs_en_val_1548.wav`, `6.54s`, `EN → HI`)

| Metric | Before (Cold Uncached Run) | After (Warm `ModelRegistry` Cached Run) | Improvement |
|---|---|---|---|
| **End-to-End Job Wall Time (`s`)** | `53.578 s` | `4.734 s` | **`11.32×` faster (`-91.2%` latency)** |
| **Effective Pipeline RTF (`wall_s / src_dur_s`)** | `8.192` | `0.724` (faster than real-time) | **`11.32×` speedup** |
| **Process Peak RSS (`MB`)** | `7,549.84 MB` (`7.37 GB`) | `7,549.84 MB` (`7.37 GB`) | **Zero additional RSS growth across 40 consecutive jobs (`peak 7,982.20 MB`)** |

---

## Improvement 2 — Non-Autoregressive VITS (`MMSTTS`) Default vs. Autoregressive `ChatterboxTTS` Tail-Loop Mitigation

### Bottleneck Observed in Phase-0b Pilot (`20261107T083326Z_E0_pilot`)
During the 8-sentence × 2-language E0 pilot (`experiments/results/metrics.json`), `ChatterboxTTS` (`ResembleAI/chatterbox` multilingual `0.5B` Llama backbone) exhibited two severe bottlenecks on Apple Silicon MPS:
1. High synthesis latency: mean `31.63 s` per clip (`RTF = 3.81`) for Hindi and `47.35 s` per clip (`RTF = 3.07`) for French, requiring a separate `.venv-tts` subprocess (`3.26 GB` worker RSS + `5.27 GB` main RSS = `8.52 GB`).
2. Autoregressive alignment-token repetition loops (`token 6486`) on French clips `1514` (`904` steps, `dur_ratio = 3.52`, `inloop CER = 0.865`) and `1531` (`534` steps, `dur_ratio = 4.80`, `inloop CER = 1.343`).

### Engineering Change (`ai/tts/mms_tts.py` + `config/models.yaml`)
Integrated `MMSTTS` (`facebook/mms-tts-hin` and `facebook/mms-tts-fra`, non-autoregressive VITS architecture with monotonic duration prediction) as the primary configurable TTS provider in `config/models.yaml`, while retaining `ChatterboxTTS` as a selectable provider in `ModelRegistry`.

### Before vs. After Measurement (`FLEURS en_us validation`)

| Metric | `ChatterboxTTS` (`E0 Pilot`, `n=8` per lang) | `MMSTTS` VITS (`Phase-1 Dev Batch`, `n=20` per lang) | Improvement |
|---|---|---|---|
| **Mean Full-Clip Synthesis / Job Time (`HI`)** | `31.63 s` (TTS only, `RTF = 3.81`) | `5.522 s` (Full ASR+MT+TTS+Eval+Export) | **`5.73×` faster end-to-end than TTS alone** |
| **Mean Full-Clip Synthesis / Job Time (`FR`)** | `47.35 s` (TTS only, `RTF = 3.07`) | `6.984 s` (Full ASR+MT+TTS+Eval+Export) | **`6.78×` faster end-to-end than TTS alone** |
| **French Duration Ratio (`mean` / `max`)** | `1.834` / `4.802` (tail loops) | `1.0633` / `1.4904` (zero tail loops) | **`-42.0%` mean duration drift; `0` runaway tails** |
| **TTS round-trip CER, same evaluator (MMS-CTC), same 8 E0 dev clips — PILOT, dev, not a result** (`experiments/results/20261107T123621Z_cer_like_for_like/metrics.json`) | Chatterbox: fr `0.0717`, hi `0.0818` (n=`8`) | MMS-TTS: fr `0.0626`, hi `0.103` (n=`8`) | **No intelligibility gain claimed.** The earlier `-79.5%` row compared Whisper round-trip CER (E0) with MMS-CTC CER (Phase-1) on different clips and was deleted (audit F-07). |

