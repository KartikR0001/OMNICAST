# System Design (§2.1)

Date: 2026-11-07 (v1 baseline design)

OMNICAST is structured as a modular, single-machine architecture on Apple Silicon (M3 Pro, 18 GB unified memory) where both the web application (`FastAPI` + background worker) and the headless CLI (`cli.py`) execute the exact same pipeline and quality-assurance engine over shared local storage.

## Architectural Layers & Components

1. **Presentation & Entry Layer (`app/main.py`, `app/templates/`, `cli.py`):**
   - **Browser Review UI:** Server-rendered HTML + `WaveSurfer.js` waveform player polling REST endpoints for live job status, per-segment playback (source vs. synthesized target), flag inspection, inline text editing, manual re-synthesis, and `WAV`/`SRT` download.
   - **Headless CLI (`cli.py`):** Exposes `omnicast run <file> --tgt hi|fr`, invoking `run_pipeline_job()` directly so batch evaluation and interactive web jobs share 100% of their execution logic.

2. **API & Asynchronous Job Layer (`app/api/`, `app/worker.py`):**
   - `FastAPI` routers (`projects.py`, `segments.py`, `export.py`) validate uploads synchronously (R1), persist a `Project` row in SQLite with status `QUEUED`, enqueue the job onto an in-process background thread worker (`JobWorker`), and return `HTTP 202 Accepted` (R10).

3. **Module-1 — Media Production Pipeline (`pipeline/`):**
   - `ingest.py` (`validate_media`, `ingest_file`): Verifies magic bytes and `ffprobe` stream metadata (format in `{wav, mp3, flac, m4a}`, size ≤ 200 MB, duration ≤ 60 min), copies the original into read-only storage (`D1 originals`), and decodes 16 kHz mono audio.
   - `segmenter.py` (`segment_and_transcribe`): Runs in-loop ASR (`WhisperMLX`) and partitions speech into timestamped `Segment` records with monotonic `[start_s, end_s]` intervals (R2).
   - Translation & Synthesis: Translates each segment via `NLLB` (`en → hi|fr`, R3) and synthesizes target audio into versioned segment files (`seg_NNN_v1.wav`, R4, R11).
   - `reconstruct.py` (`reconstruct_timeline`, `write_srt`): Places accepted segment audio onto the master timeline and generates synchronized `.wav` and `.srt` outputs (R4, R8).

4. **Module-2 — Quality Detection & Verified Selective Repair (`quality/`):**
   - `detectors.py` (`evaluate_segment`): Computes D1 round-trip CER using held-out `MMSCTC` (a non-Whisper CTC model family) with Indic-safe Unicode normalization, D2 duration ratio (`tts_dur / src_dur`), and D3 acoustic checks (peak clipping, RMS silence, empty buffer), emitting a `QualityReport` and defect flags (`content`, `timing`, `acoustic`, `translation`) (R5).
   - `policy.py` (`RepairPolicy.decide`): Rule-based v0 policy mapping active defect flags and attempt count (`< 2`) to `ACCEPT`, `REGENERATE_TTS`, `RETRANSLATE`, or `HUMAN_REVIEW`.
   - `repair.py` (`RepairEngine.run_segment_repair`): Executes the chosen corrective action into a new versioned audio file (`seg_NNN_v2.wav`), re-runs `evaluate_segment()`, and accepts the candidate only if total defect flags decrease and CER does not regress; otherwise rolls back the active version pointer and logs the outcome in `RepairAction` (R6).

5. **Model Registry & Storage Layer (`ai/registry.py`, `app/db.py`):**
   - `ModelRegistry`: Reads `config/models.yaml` (R12), instantiates wrappers lazily on first use, and supports explicit unloading to stay within the 18 GB unified memory ceiling.
   - **Data Stores:** SQLite (`omnicast.db` holding `projects`, `segments`, `quality_reports`, `repair_actions`) plus structured filesystem directories (`storage/originals/`, `storage/segments/`, `storage/exports/`).

