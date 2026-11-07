# 3.2 Key System Features and Novel Engineering Aspects

OMNICAST Phase-1 is engineered as a production-grade, local-first AI dubbing and quality assurance studio running natively on Apple Silicon (`M3 Pro, 18 GB unified RAM`):

1. **Defense-in-Depth Media Ingestion (`pipeline/ingest.py`, R1, R9, R11):**
   - Validates file existence, non-zero byte size, and maximum file size ($\le 200\text{ MB}$, HTTP `413`),
   - Verifies binary magic-byte signatures (`RIFF/WAVE`, `ID3`/MPEG sync, `fLaC`, ISO `ftyp`) against declared file extensions to block spoofed files (HTTP `415`),
   - Runs `ffprobe` container/stream inspection ($\le 60\text{ min}$ duration limit) and an error-strict `ffmpeg -xerror` stream decode check to catch truncated frames (HTTP `400`),
   - Preserves the uploaded source recording in `storage/originals/` with read-only permissions (`0o444`, `R11`) and normalizes working audio to $16\text{ kHz}$ mono `float32` WAV.
2. **Energy-Aware Long-Form Segmentation (`pipeline/segmenter.py`, R2):**
   - Implements a WhisperX-inspired minimum-RMS-energy **Cut & Merge** windowing pass ($\le 28\text{ s}$ windows) followed by `WhisperMLX` transcription and strict boundary normalization (monotonic, non-overlapping timestamps clamped to $[0, \text{duration}]$).
3. **Config-Driven Multi-Backend Model Registry (`ai/registry.py`, `config/models.yaml`, R12):**
   - Lazily instantiates and caches `WhisperMLX`, `NLLB`, `MMSTTS` (fast local VITS synthesis for `hi`, `fr`, `de`, `es`), `ChatterboxTTS` (isolated Python 3.11 MPS subprocess worker for zero-shot voice cloning), and `MMSCTC` (`facebook/mms-1b-all` held-out evaluator).
   - Reduces multi-segment model initialization overhead from $O(N)$ loads to $O(1)$ per process while keeping combined resident memory under $8.6\text{ GB}$ on an $18\text{ GB}$ machine.
4. **Defect Detection D1–D4 (`quality/detectors.py`, R5):**
   - Computes per-segment **D1 Content Intelligibility** (held-out `MMS-1B-all` CTC Character Error Rate against target text), **D2 Timing Fit** ($\text{duration\_ratio} = d_{\text{gen}} / d_{\text{src}}$), **D3 Acoustic Integrity** (sample clipping fraction, frame-level silence ratio, and minimum audio duration), and **D4 Empty-Translation Check** (non-empty target only; the back-translation `chrF` branch is not called in Phase-1 — audit F-11), storing `NULL` (`None`) whenever a metric is uncomputable.
5. **Verified Selective Repair with Immutable Versioning (`quality/policy.py`, `quality/repair.py`, R6, R11):**
   - Executes deterministic Rule-Based Policy v0 (`ACCEPT`, `REGENERATE_TTS`, `RETRANSLATE`, `HUMAN_REVIEW`) with a hard cap of `max_attempts = 2`.
   - Writes every candidate repair to a new versioned file (`seg_000_v2.wav`, `seg_000_v3.wav`) and commits it **only** if `verify_candidate()` confirms a strict reduction in active defect flags without CER regression; otherwise rolls back to the prior verified version and logs the full before/after audit record in SQLite (`repair_actions`).
6. **Interactive WaveSurfer/Canvas Review Studio & Unified CLI (`app/`, `cli.py`, R7, R8, R10):**
   - Provides a non-blocking FastAPI web application (`POST /api/projects` returning `202 Accepted` backed by `JobWorker` and SQLite WAL mode) and an HTML5/Canvas waveform review studio where users inspect flagged segments, edit translations inline, trigger single-segment regeneration (`POST /regenerate`), and export reconstructed `.wav` and `.srt` files.

