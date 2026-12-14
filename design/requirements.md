# OMNICAST Phase-1 Requirements Specification (§1.4)

Date: 2026-11-07

| ID | Requirement | Type | Priority | Module |
|---|---|---|---|---|
| **R1** | Upload WAV/MP3/FLAC/M4A. Validate format (`ffprobe` + magic-byte file signature), size ≤ 200 MB, and duration ≤ 60 min. Reject invalid/corrupt files with a clear machine- and human-readable reason. | Functional | High | Module-1 (`pipeline/ingest.py`) |
| **R2** | Transcribe English speech into timestamped segments using the local ASR model interface. | Functional | High | Module-1 (`pipeline/segmenter.py`, `ai/asr/whisper_mlx.py`) |
| **R3** | Translate each segment transcript into the selected target language (`hi`, `fr`). | Functional | High | Module-1 (`ai/translation/nllb.py`) |
| **R4** | Synthesize target-language speech for each segment and reconstruct full-length timeline-aligned output audio. | Functional | High | Module-1 (`ai/tts/`, `pipeline/reconstruct.py`) |
| **R5** | Execute per-segment automated quality checks—D1 round-trip CER (via held-out `MMSCTC` + Indic-safe `normalize()`), D2 duration ratio (`generated_dur / source_dur`), and D3 acoustic integrity (clipping fraction, silence ratio, empty audio)—that compute raw metrics and set defect flags (`content`, `timing`, `acoustic`). | Functional | High | Module-2 (`quality/detectors.py`) |
| **R6** | Perform selective segment repair (`REGENERATE_TTS`, `RETRANSLATE`, `HUMAN_REVIEW`): verify every candidate repair against pre-repair flags and CER, roll back to the prior version if quality does not improve or CER degrades, cap retries at 2 attempts before routing to `HUMAN_REVIEW`, and persist an immutable `RepairAction` audit log row per attempt. | Functional | High | Module-2 (`quality/policy.py`, `quality/repair.py`) |
| **R7** | Provide a web review page (FastAPI/Jinja2 with native HTML5 `<audio>` players and a canvas waveform of the reconstructed output) to play source and generated segment audio, inspect quality metrics and defect flags, edit segment translation text, and trigger on-demand single-segment regeneration with verification. | Functional | Medium | App UI (`app/templates/`, `app/api/segments.py`) |
| **R8** | Export reconstructed target-language `WAV` audio and monotonic timestamped `SRT` subtitles. | Functional | Medium | Module-1 (`app/api/export.py`, `pipeline/reconstruct.py`) |
| **R9** | Job and segment statuses reflect real backend state; failures record explicit error reasons; zero mocked outputs in any production code path. | Non-functional | High | System-wide (`app/models.py`, `app/worker.py`) |
| **R10** | Long-running pipeline jobs execute asynchronously in a background worker; `POST /api/projects` returns HTTP `202 Accepted` immediately and the API remains responsive during job execution. | Non-functional | Medium | Backend (`app/worker.py`, `app/api/projects.py`) |
| **R11** | Strictly local inference on Apple Silicon (no external/cloud model APIs); uploaded originals are stored read-only and never overwritten; segment audio files are versioned (`seg_NNN_v1.wav`, `seg_NNN_v2.wav`). | Non-functional | High | Storage & AI (`ai/registry.py`, `pipeline/ingest.py`) |
| **R12** | Every AI model sits behind a uniform interface (`ComponentResult`); model IDs and parameters are configured in `config/models.yaml` and thresholds in `config/quality.yaml`. Switching provider at run time is supported for the TTS stage (`mms_tts` / `chatterbox`); ASR and MT provider switching is deferred to Phase-2. | Non-functional | Medium | AI Layer (`ai/base.py`, `ai/registry.py`) |



> **Revision 2026-11-11 (as-built restatement, re-audit 20261109-1343 finding N-02):** R7 originally named `WaveSurfer.js`, which was never used; the review page uses native HTML5 `<audio>` players and a canvas waveform. R12 originally implied that every model provider is selectable in config; only the TTS provider swap is implemented. Both are recorded as deviations in `review/phase1/deviations.md` (rows 4 and 5).
