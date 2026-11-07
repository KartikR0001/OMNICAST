# OMNICAST: pretrained model audit (documentation pass)

- **Date:** 2026-11-07
- **Hardware target:** Apple M3 Pro, 18 GB unified memory, no CUDA. The options are PyTorch MPS/CPU, MLX, CoreML, ONNX and whisper.cpp.
- **Method:** I read model cards, READMEs, LICENSE files and dataset cards with WebFetch. No weights were downloaded and nothing was run.
- **Companion file:** `model_audit.csv` (58 rows, 20 columns). It is the authoritative per-model record and gives source URLs for every row.

**Conventions**
- **NOT STATED:** the primary source is silent on the point.
- **UNVERIFIED:** the claim comes from a secondary source or was inferred, and was not read in the primary licence or card.
- **(ESTIMATE):** memory figures are params × bytes per weight unless the card gives a figure.
- **Code vs. weights licences:** they are listed separately in the CSV and differ often.
- **Not legal advice:** before anything ships, a person should read each licence. This applies especially to the Indic Open Model License, GPL-on-weights, the Gemma ToU and the NVIDIA OML, whose full texts I did not read.

---

## 0. Headline findings

1. **Indic ASR changed in Sept 2026.** AI4Bharat's own cards (IndicConformer, IndicTrans2, Indic Parler-TTS, IndicF5) now point to successors from **Bodhan AI**: Indic-Transcribe, Indic-Translate and Indic-Speak.
   - All three use a custom **Indic Open Model License v1.0 (IOML)** and are gated.
   - IOML allows commercial use royalty-free, but with conditions. Derivatives must be shared under the same licence. Hosting the model as an API/service for others needs written approval, unless you are academic, nonprofit or government, or release an equivalent open model within 90 days. A separate licence is needed above 500M MAU or $250M revenue. There is also a prohibited-use list.
   - Academic research is fine. A hosted commercial OMNICAST would trigger the approval clause.
2. **NVIDIA Parakeet v3 and Canary v2 cover no Indic languages.** Both are CC-BY-4.0 and Mac-runnable via mlx-audio or FluidAudio, but they cover 25 European languages only. Use them only as English/European comparators.
3. **Some widely used models have non-commercial weights.**
   - CC-BY-NC: NLLB-200, SeamlessM4T v2, MMS (ASR and TTS), F5-TTS v1, rumik-oss-1.
   - CC-BY-NC-SA: CometKiwi-22/23 and xCOMET (also gated), NISQA.
   - XTTS-v2's Coqui Public Model License restricts the **outputs** as well as the model. Coqui no longer exists, so there is nobody to buy a commercial licence from.
4. **pyannote community-1 is the best documented open diarizer.** Code is MIT, weights are CC-BY-4.0, and access is gated by HF token and accepting its conditions. It beats 3.1 on 10 of 12 benchmarks. Apple-native CoreML ports exist (FluidAudio, speakrs). PyTorch MPS has reported failures, so plan for CPU or CoreML.
5. **WhisperX word alignment has default aligners only for hi, te, ml and ur** among Indic languages. Tamil, Bengali, Marathi, Kannada, Gujarati and Punjabi need a custom wav2vec2/CTC aligner.
6. **The newest Indic TTS options:**
   - **Maya 2 Native** (2026-10-25): Apache-2.0, 11 Indic languages plus English, cloning from a 3–10 s reference with ECAPA conditioning. Its card documents CUDA only. An MLX port exists via mlx-audio but is third-party and untested.
   - **Indic-Speak**: IOML, no cloning, 13 production languages.
   - **Indic-Mio**: Apache-2.0, 22 languages, cloning, but no benchmarks.
7. **Do not use ECAPA for speaker-similarity evaluation of Maya 2.** Maya 2 is conditioned on ECAPA embeddings, so an ECAPA-based similarity score would be self-referential and inflated. Use a different embedding family (WeSpeaker ResNet or ERes2NetV2) as the primary similarity judge.

---

## 1. Per-task comparison

### 1.1 ASR (multilingual, timestamps, word alignment)

| Model | Indic coverage | Weights licence | Timestamps | Mac path | Indic evidence read |
|---|---|---|---|---|---|
| Whisper large-v3 | hi, ta, bn, te, mr, gu, kn, ml, pa, ur, as, ne, sa, sd (no Odia) | Apache-2.0 (HF) / code MIT | segment + word (DTW); WhisperX for forced alignment | **Strong**: whisper.cpp Metal+ANE, mlx-whisper | Vaani Hindi WER 26.8 |
| Whisper large-v3-turbo | same | MIT | same | Strong | Open ASR mean WER 7.83 (English-centric) |
| IndicConformer 600M | 22 scheduled | MIT, **gated** | not documented | ONNX/CPU; third-party CoreML RNNT | Vaani Hindi WER 13.2; Voice of India avg 17.8 |
| **Indic-Transcribe-core** (Bodhan, Canary-1B-v2 FT) | 22 + Bhojpuri, Bhili, Indian-English; code-mixed; LID | **IOML**, gated | not documented on card (base Canary has word TS; whether it survives fine-tuning is UNVERIFIED) | HF transformers path, no NeMo; Mac UNTESTED; ~2.4 GB bf16 | Voice of India OIWER 8.7 (hi 3.5, bn 4.3, mr 5.7), vendor-reported |
| Indic-Transcribe-flex | 27; native, mixed-script (ITN) or romanized output | IOML, gated | — | as above | VoI 11.3 |
| MMS-1b-all | 1162 incl. most Indic | **CC-BY-NC** | CTC (alignable) | CPU/MPS | Open ASR mean WER 22.54 |
| OWSM v4 medium | not stated | CC-BY-4.0 | utterance-level | CPU | no numbers on card |
| Parakeet-TDT-0.6B-v3 / Canary-1B-v2 | **none** | CC-BY-4.0 | word/segment | mlx-audio, FluidAudio | n/a |

**Caveats**
- Indic-Transcribe accepts at most 45 s per pass, so it must be chunked with VAD.
- It handles single-speaker audio only, so diarize first.
- Its LID confuses Bhojpuri, Maithili and Urdu with Hindi. Pass `lang` explicitly.
- Whisper hallucinates on silence and music, so always gate it with VAD.

### 1.2 VAD

| Model | Licence | Notes |
|---|---|---|
| **Silero VAD v6.2.3** (2026-09-23) | MIT / MIT | ~2 MB; 8/16 kHz only; <1 ms per chunk on CPU; ONNX; already built into whisper.cpp, faster-whisper and FluidAudio |
| pyannote segmentation-3.0 | MIT, **gated** | Also does overlapped-speech detection (powerset); 10 s chunks; useful because Whisper/WhisperX handle overlap poorly |

### 1.3 Speaker diarization

| Model | Licence | Gated | DER read (no collar) | Mac |
|---|---|---|---|---|
| **pyannote community-1** (pyannote.audio 4.x) | code MIT; weights **CC-BY-4.0** | Yes | AMI-IHM 17.0, DIHARD3 20.2, VoxConverse 11.2, CALLHOME 26.7 | CPU documented; MPS flaky in issues; CoreML via FluidAudio |
| pyannote 3.1 | MIT | Yes | AMI-IHM 18.8, DIHARD3 21.7 | CPU |
| Sortformer 4spk v2.1 | NVIDIA Open Model License | No | DIHARD3 19.49, CALLHOME 10.10, AMI-IHM 15.90 | mlx-audio, FluidAudio (third-party) |

**Sortformer caveats:** it handles at most 4 speakers, is trained mainly on English, and degrades on long recordings. The card points to Nemotron-3-Diarization (8 speakers) as its successor, which was not audited here.

### 1.4 Machine translation

| Model | Indic coverage | Weights licence | Size / Mac | Evidence |
|---|---|---|---|---|
| **IndicTrans2** (1B; dist 200M/320M) | 22 scheduled ↔ En, plus Indic↔Indic | **MIT**, gated | CT2 CPU models shipped; 200M is light | IN22-Gen chrF++ En→Indic 46.4 / Indic→En 62.5 (reported on Bodhan card) |
| Indic-Translate (Bodhan, Gemma-4-E4B FT) | 22 ↔ En; romanized/code-mixed; document-level | IOML, gated | **15.9 GB bf16; card says ≥24 GB GPU → not feasible on 18 GB without quantization (untested)** | En→Indic 47.7 / Indic→En 60.4 |
| TranslateGemma 4B | WMT24++ incl. hi, bn, ta, te, mr, gu, kn, ml, pa | Gemma ToU, gated | ~8 GB bf16, feasible | WMT24++ MetricX 5.32, COMET 81.6 |
| Sarvam-Translate (Gemma 3 4B FT) | 22 ↔ En | **GPL-3.0** tag on weights (legally unusual) | ~8 GB | no benchmarks on card |
| NLLB-200 distilled 600M/1.3B | ~20 Indic codes | **CC-BY-NC**; card says "not for production" | light | metrics not on card |
| SeamlessM4T v2 | text: many Indic; speech output only hi, bn, te (ta and mr are text-only) | **CC-BY-NC** | 2.3B | not on card |
| MADLAD-400 3B | not itemized on card | Apache-2.0 | ~6 GB | images only |

### 1.5 TTS (multilingual, Indic, speaker-conditioned)

| Model | Indic | Cloning | Weights licence | Mac evidence |
|---|---|---|---|---|
| **Maya 2 Native** (2026-10-25) | as, bn, gu, hi, kn, ml, mr, or, pa, ta, te | **Yes**: 3–10 s reference plus transcript; ECAPA conditioning | **Apache-2.0** (Mimi codec CC-BY-4.0) | card CUDA-only; mlx-audio port (untested); ~5 GB bf16 |
| **Indic Parler-TTS** | 21 official (incl. hi, ta, bn, te, mr) | No; text description plus 69 named voices | Apache-2.0, **gated** | PyTorch (untested MPS), 0.9B |
| **IndicF5** | 11 (as, bn, gu, hi, kn, ml, mr, or, pa, ta, te) | Yes (reference plus transcript); consent clause | MIT per card; training-data restrictions claimed by third parties (UNVERIFIED) | third-party MLX port |
| Indic-Speak (Bodhan) | 13 production + 10 preview | **No**; library voices only, from consenting artists | IOML, gated | community MLX port; ~7.5 GB |
| Indic-Mio (SPRINGLab) | 22 + En | Yes | Apache-2.0 (dataset licences unverified) | small (0.6B); no benchmarks |
| XTTS-v2 | Hindi only | Yes (6 s) | **CPML: non-commercial incl. outputs** | CPU |
| Chatterbox Multilingual V3 | Hindi only | Yes | MIT; **repo archived Aug 2026**; Perth watermark | `mps` device documented |
| Kokoro-82M | Hindi only (grade C) | No | Apache-2.0 | excellent (MLX/CoreML) |
| MMS-TTS | many (per-language VITS) | No | **CC-BY-NC** | tiny |
| Piper | hi, bn, te, mr, ml, ne directories seen | No | engine **GPL-3.0**; licences are per voice | CPU ONNX |
| F5-TTS v1 / CosyVoice 3 / Parler multilingual | none | F5/Cosy yes | F5 **CC-BY-NC**; Cosy Apache-2.0; Parler Apache-2.0 | — |
| rumik-oss-1 | 21 Indic | not stated | **CC-BY-NC** | CUDA required |

### 1.6 Speaker embeddings (similarity)

| Model | Licence | EER read | Note |
|---|---|---|---|
| SpeechBrain ECAPA (spkrec-ecapa-voxceleb) | Apache-2.0 | 0.80% Vox1-clean | Sensitive to input sample rate (HF discussion #15). **Circular for Maya 2.** |
| WeSpeaker ResNet34 / ResNet293 | code Apache-2.0; weights follow dataset (VoxCeleb CC-BY-4.0) | ResNet293 0.447%, ResNet34 0.723% | ONNX exports; VoxBlink2 multilingual models on ModelScope |
| 3D-Speaker ERes2NetV2 / CAM++ | code Apache-2.0; **weights licence not stated** | ERes2NetV2 0.61%, CAM++ 0.65% | trained on 200k speakers |
| WavLM-base-plus-sv | **CC-BY-SA-3.0** (UniSpeech repo) | not on card | English pretraining; threshold depends on dataset |

### 1.7 MT quality estimation (reference-free)

| Model | Licence | Gated | Mac | Note |
|---|---|---|---|---|
| CometKiwi-22 (InfoXLM-large) | **CC-BY-NC-SA-4.0** | Yes | feasible (~2.3 GB) | de-facto research QE standard |
| CometKiwi-23 XL | CC-BY-NC-SA-4.0 | Yes | **≥15 GB GPU per card**, marginal | |
| MetricX-24 hybrid (Large/XL/XXL) | **Apache-2.0** | No | Large feasible | Supports a QE mode. WMT24 avg corr Large-hybrid 0.705, QE-Large 0.683. Indic pairs not in reported evals. |
| xCOMET-XL | CC-BY-NC-SA-4.0 | Yes | heavy | QE mode not documented on card |
| COMET-22 (wmt22-comet-da) | Apache-2.0 | No | feasible | reference-based only |
| IndicCOMET | UNVERIFIED | — | — | reference-based; Indic MQM for 5 languages |

### 1.8 Speech quality / MOS prediction

| Model | Licence | Fit |
|---|---|---|
| **UTMOSv2** | MIT (code + HF) | TTS naturalness; VoiceMOS 2024 1st in 7 of 16 metrics; training data mostly English/Japanese (unverified), **not validated on Indic** |
| DNSMOS (P.835 / P.808) | code MIT; ONNX model licence not separately stated | Noise and enhancement quality, not naturalness; trivially cheap via ONNX |
| TorchAudio-Squim | torchaudio licence; torchaudio is in **maintenance mode since 2.9** | Reference-free STOI/PESQ/SI-SDR estimates |
| NISQA / NISQA-TTS | code MIT; **weights CC-BY-NC-SA** | Research only |
| Audiobox Aesthetics | CC-BY-4.0 (most of repo) | Production-quality axis; complementary |

---

## 2. Recommendations

### (a) Research use (non-commercial academic OK)

| Task | Primary | Fallback | Licence flags |
|---|---|---|---|
| ASR | **Whisper large-v3 via mlx-whisper or whisper.cpp** (multilingual, timestamps) **and Indic-Transcribe-core** for Indic accuracy | IndicConformer 600M (MIT, ONNX) | Indic-Transcribe: IOML, gated, academic OK; IndicConformer gated |
| Word alignment | WhisperX for hi/te/ml/ur; for ta/bn/mr etc. use a CTC forced aligner, e.g. IndicConformer CTC or MMS (aligner choice to be piloted) | whisper.cpp / mlx-whisper DTW word timestamps (experimental) | MMS weights are NC (acceptable here) |
| VAD | **Silero VAD v6** | pyannote segmentation-3.0 (adds overlap detection) | segmentation-3.0 gated |
| Diarization | **pyannote community-1** (CPU, or CoreML via FluidAudio) | Sortformer v2.1 (≤4 speakers) | community-1 gated, CC-BY attribution |
| MT | **IndicTrans2** (1B or distilled) for Indic↔En | TranslateGemma 4B (other pairs; MT-LLM baseline); NLLB-200 1.3B (NC) as a classic baseline | IndicTrans2 gated; Gemma ToU |
| TTS | **IndicF5** (cloning, 11 languages) and **Indic Parler-TTS** (no cloning, 21 languages) | Maya 2 Native (if MLX/CPU proves workable); XTTS-v2 for Hindi baseline only | XTTS CPML NC incl. outputs; consent required for any cloning |
| Speaker similarity | **WeSpeaker ResNet34-LM (ONNX)** as primary judge | SpeechBrain ECAPA (second judge, **not** for Maya 2), ERes2NetV2 | ERes2NetV2 weights licence unclear |
| MT QE | **CometKiwi-22** | MetricX-24-hybrid-Large in QE mode | CometKiwi NC-SA and gated |
| Speech quality | **UTMOSv2** plus DNSMOS | Squim objective, NISQA-TTS | NISQA NC; validate against a small human MOS |

### (b) Potential commercial product

| Task | Primary | Fallback | Licence caveats |
|---|---|---|---|
| ASR | **Whisper large-v3 / turbo** (Apache/MIT) | **IndicConformer 600M** (MIT; check gated terms) | Indic-Transcribe usable commercially, but **hosting OMNICAST as a service for others needs Bodhan's written approval**. Derivatives (e.g., fine-tunes) are share-alike. |
| Word alignment | WhisperX (BSD-2) with **per-language aligners whose licences you verify** | IndicConformer CTC alignment | Many community wav2vec2 aligners have unclear licences. **Avoid MMS (NC).** |
| VAD | Silero VAD (MIT) | segmentation-3.0 (MIT) | — |
| Diarization | pyannote community-1 (CC-BY-4.0, attribution) | pyannote 3.1 (MIT) | Sortformer: read the NVIDIA OML before use |
| MT | **IndicTrans2** (MIT) | TranslateGemma 4B (Gemma ToU), MADLAD-400 3B (Apache) | **No NLLB or Seamless (NC).** Sarvam-Translate's GPL-3.0 on weights needs legal review. Indic-Translate: IOML conditions apply, and it is too large for the laptop anyway. |
| TTS | **Maya 2 Native** (Apache-2.0, cloning; Mimi CC-BY-4.0 attribution) | Indic Parler-TTS (Apache-2.0, gated, no cloning) | **No XTTS, F5-TTS, MMS-TTS or rumik-oss-1** (NC). IndicF5: verify training-data licences first. Indic-Speak: IOML hosting clause. Maya ships **no watermark**, so add disclosure and consent logging. |
| Speaker embeddings | SpeechBrain ECAPA (Apache) / WeSpeaker VoxCeleb models (CC-BY-4.0) | — | VoxCeleb data terms; **WavLM-sv is CC-BY-SA** (share-alike) |
| MT QE | **MetricX-24 hybrid (Apache-2.0)** | COMET-22 (Apache-2.0, needs references) | **CometKiwi and xCOMET are NC-SA**; commercial use needs Unbabel authorization |
| Speech quality | UTMOSv2 (MIT) + DNSMOS (MIT code) | Squim (torchaudio) | Confirm training-dataset terms (BVCC/SOMOS/Blizzard) if scores are exposed in a product; NISQA weights NC |

---

## 3. Blocking issues and risks

- **Gated weights** (each needs an HF token and agreement; budget a day for approvals):
  - pyannote segmentation-3.0, 3.1 and community-1
  - IndicConformer, IndicTrans2, Indic Parler-TTS, IndicF5
  - All Bodhan models
  - CometKiwi and xCOMET
  - TranslateGemma
- **Non-commercial:**
  - CC-BY-NC: NLLB, SeamlessM4T v2, MMS, F5-TTS, rumik-oss-1
  - CC-BY-NC-SA: CometKiwi, xCOMET, NISQA
  - CPML (output-restricted): XTTS-v2
- **No or unverified Mac support:**
  - Maya 2 Native card targets Linux and CUDA 12.8 only.
  - Indic-Transcribe has no Apple documentation.
  - Indic-Translate needs ≥24 GB of GPU memory.
  - rumik-oss-1 requires CUDA.
  - CosyVoice's text frontend (ttsfrd) is Linux x86 only.
  - faster-whisper is CPU-only on Mac.
  - pyannote on MPS has reported failures.
- **No Indic support:** Parakeet v3, Canary v2, CosyVoice 3, F5-TTS base, Parler multilingual. Sortformer is English-trained.
- **Maintenance risks:** Chatterbox was archived in Aug 2026. Coqui is defunct (XTTS community fork only). TorchAudio is in maintenance mode since 2.9, which affects Squim.
- **Evaluation-validity risks:**
  - The Indic benchmarks I read (Voice of India, Vaani) appear on vendor cards.
  - The MOS predictors and QE models were not validated on Indic languages.
  - ECAPA similarity is circular for Maya 2.

---

## 4. Pilot plan (benchmark first on real OMNICAST data)

**Memory budget (18 GB unified):** run one heavy model at a time. Keep peak RSS under ~12 GB and log it.

### Phase 1: ASR + VAD + diarization (week 1)

**Data**
- 30–60 min of real OMNICAST audio per target language (hi, ta, bn, te, mr minimum), with human transcripts.
- Include at least 2 multi-speaker files with manual speaker turns.
- Add the public dev sets FLEURS, IndicVoices or Kathbath subsets for comparability.

**Systems**
1. Silero v6 → Whisper large-v3 (mlx-whisper)
2. Silero v6 → Whisper large-v3-turbo (whisper.cpp Metal)
3. Silero v6 → IndicConformer (ONNX CPU, CTC and RNNT)
4. Silero v6 → Indic-Transcribe-core (HF path on MPS, falling back to CPU, chunks ≤30 s)

**Measure**
- WER and CER per language, normalized: native script, no punctuation, numerals policy fixed.
- Code-mixed segment error.
- Hallucination rate: insertions in non-speech regions.
- RTF and peak memory on the M3 Pro.

**Timestamps**
- WhisperX alignment for hi/te.
- A CTC forced aligner for ta/bn/mr.
- Measure word-boundary error (median |Δ| ms) against 5 minutes of hand-aligned words per language.

**Diarization**
- pyannote community-1 on CPU vs. FluidAudio CoreML vs. Sortformer v2.1 (mlx-audio).
- Measure DER and JER at collar 0 and 0.25 s, overlap-only DER, and speaker-count error.

### Phase 2: MT + QE (week 2)

**Data**
- ASR-gold transcripts of the pilot audio, translated by humans for 200 segments per language pair.
- Add IN22-Conv or FLORES-200 devtest.

**Systems**
- IndicTrans2-1B
- IndicTrans2-dist-200M
- TranslateGemma-4B
- NLLB-200-1.3B (research baseline)

Evaluate on ASR-gold input and also on ASR-output input to measure error propagation.

**Measure**
- chrF++ and COMET-22 (reference-based).
- QE validity: Spearman/Kendall between CometKiwi-22 and MetricX-24-QE scores and human DA/MQM ratings on ~100 segments per pair. This decides which QE model is trustworthy for Indic.

### Phase 3: TTS + speaker similarity + MOS (week 3)

**Consent first:** record 3–5 consenting speakers (signed consent; store the consent ID with every generated file). Collect 10 s reference clips and 50 test sentences per language.

**Systems**
- IndicF5 (cloning)
- Indic Parler-TTS (no cloning)
- Maya 2 Native (if the MLX port runs; otherwise flag it as needing cloud GPU)
- XTTS-v2 (Hindi research baseline only)

**Measure**
- **Intelligibility:** round-trip CER using Phase-1's best Indic ASR. Use a different ASR from any used in the TTS system's own evaluation.
- **Speaker similarity:** cosine on WeSpeaker ResNet34-LM (primary) and ERes2NetV2. Report ECAPA only for non-Maya systems.
- **Quality:** UTMOSv2 and DNSMOS OVRL.
- **Human check:** a small MOS/SMOS listening test (≥10 native listeners × 20 clips per language) to check whether UTMOSv2 ranks systems correctly for Indic speech.
- **Cost:** RTF and peak memory.

### Phase 4: Decision gate

For each task, take forward the cheapest model that is within 10% relative of the best on the pilot metrics, runs locally on the M3 Pro and meets the licence track (research vs. commercial). Record:
- licence acceptance dates and gated-access approvals
- model commit hashes

These are needed for reproducibility in the paper.

---

## 5. Items not verified in this pass (follow-up)

- Full texts of the Indic Open Model License v1.0, NVIDIA Open Model License, Gemma ToU and Llama 3.2 licence. I relied on card summaries or deeds.
- Per-voice Piper licences for hi, bn, te, mr, ml and ne, and whether ta and gu voices exist.
- IndicF5 training-data licensing (IndicTTS, LIMMITS, Rasa, IndicVoices-R terms) for commercial use.
- Indic-Transcribe word-timestamp support.
- MPS execution of Indic-Transcribe, Maya 2 and Indic Parler-TTS.
- MetricX/CometKiwi reliability on Indic pairs.
- IndicCOMET licence and checkpoints.
- 3D-Speaker weights licence.
- mlx-examples licence text.
- Kokoro EVAL.md and UTMOSv2 paper details.
