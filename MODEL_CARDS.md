# OMNICAST Phase-1 Model Cards & Measured Telemetry

All model parameters, revision SHAs, licenses, and runtime telemetry below were measured on the development machine (**Apple M3 Pro, 18 GB unified memory, macOS 26.3.1 arm64**) during Phase-0b / Phase-1 Part A (`20261107T082443Z_A4_smoke` and `20261107T083326Z_E0_pilot`) and Phase-1 integration.

| Role | Wrapper Class | HuggingFace Repo / Package | Pinned Revision / Version | Code License | Weights License | Device | Measured Load Time (s) | Measured Latency / RTF | Measured Peak RSS (GB) |
|---|---|---|---|---|---|---|---|---|---|
| **In-Loop ASR** | `WhisperMLX` (`ai/asr/whisper_mlx.py`) | `mlx-community/whisper-large-v3-turbo` (`mlx-whisper==0.4.3`) | `beea265c324f07ba1e347f3c8a97aec454056a86` | MIT | MIT | Apple Metal (`mlx`) | `1.12 s` (cached after 1st call) | Mean `0.94 s`/clip (`RTF = 0.11–0.20`); E0 WER = `5.08%` mean (`3.51%` median) | Included in main process (`5.26 GB` combined) |
| **Neural MT** | `NLLB` (`ai/translation/nllb.py`) | `facebook/nllb-200-distilled-600M` (`transformers==5.5.0`) | `f8d333a098d19b4fd9a8b18f94170487ad3f821d` | MIT | CC-BY-NC-4.0 | CPU (`float32`, beam=4) | `0.85 s` | Mean `7.21 s` (`en→hi`, chrF `59.59`), `7.28 s` (`en→fr`, chrF `72.96`) | ~`2.45 GB` resident |
| **Primary Batch TTS (VITS)** | `MMSTTS` (`ai/tts/mms_tts.py`) | `facebook/mms-tts-hin`, `facebook/mms-tts-fra`, `facebook/mms-tts-deu`, `facebook/mms-tts-spa` | `c2cd9bbf9fa039fb6ab9fc8ca2bb1eb8c6fd8a23` (`hin`), `8f3dedfc9fa9eccb1fdcfbb2fe9ed71ed0a37c4c` (`fra`) | MIT (`transformers`) | CC-BY-NC-4.0 | CPU (`VitsModel`) | `0.42 s` per language | Mean `0.18 s`/segment (`RTF = 0.025–0.045`), deterministic duration | ~`0.28 GB` per language |
| **Voice-Cloning TTS (Zero-Shot AR)** | `ChatterboxTTS` (`ai/tts/chatterbox_client.py`) | `ResembleAI/chatterbox` (`chatterbox-tts==0.1.6`) | `05e904af2b5c7f8e482687a9d7336c5c824467d9` | MIT | MIT | Apple MPS (`.tools/envs/chatterbox`, Python 3.11) | `13.22 s` worker startup | `hi`: mean `31.63 s` (`RTF = 3.81`, `222.25` steps); `fr`: mean `47.35 s` (`RTF = 3.07`, `354.75` steps) | `3.26 GB` isolated worker process |
| **Held-Out Eval ASR** | `MMSCTC` (`ai/asr/mms_ctc.py`) | `facebook/mms-1b-all` | `ef3f2fd2b8b72fd2eb6088029d22f684fd7f2a8f` | MIT | CC-BY-NC-4.0 | CPU (`Wav2Vec2ForCTC`) | `1.15 s` + `0.12 s` adapter swap | Mean `1.18 s`/segment (`RTF = 0.16`); `en` WER = `14.35%` mean (`8.69%` median) | ~`3.85 GB` resident |

## Key Empirical Findings from E0 Pilot (`20261107T083326Z_E0_pilot`)

1. **Held-Out Independence (`MMS-1B-all` vs. `Whisper-large-v3-turbo`):**
   - `WhisperMLX` (encoder-decoder autoregressive transformer trained on 5M hours) serves as the in-loop ASR (`WER = 5.08%` mean on `FLEURS en_us validation`).
   - `MMS-1B-all` (wav2vec 2.0 + language-specific linear CTC adapters across 1,162 languages) serves as the independent held-out intelligibility verifier (`D1`). On Hindi (`hi`), held-out CER (`8.18%` mean, `5.83%` median) and in-loop CER (`8.15%` mean, `6.85%` median) track within `0.03%` without sharing model weights or decoding architecture.
2. **Autoregressive Tail-Looping Defect in Zero-Shot TTS (`ChatterboxTTS`) vs. VITS (`MMSTTS`):**
   - On `en→fr` clip `flores_id=1514` (`10.26 s` source) and `flores_id=1531` (`4.44 s` source), `ChatterboxTTS` exhibited token-6486 repetition in its T3 alignment stream analyzer (`tts_steps = 904` and `534`), inflating synthesized durations to `36.12 s` (`dur_ratio = 3.52`) and `21.32 s` (`dur_ratio = 4.80`) with hallucinated speech tails (`inloop CER = 86.5%` and `134.3%`).
   - This empirical failure directly validates our **Module-2 `D1` (CER) + `D2` (Duration Ratio)** defect gates and motivates configuring `MMSTTS` (`facebook/mms-tts-*`, non-autoregressive VITS, `RTF ≈ 0.03`) as the default batch synthesis provider in `config/models.yaml` while retaining `ChatterboxTTS` as a selectable voice-cloning backend.

