# Key Design Decisions & Alternatives Considered (§2.3)

Date: 2026-11-07

## Decision 1 — Disjoint Held-Out ASR Family (`MMSCTC`) for Round-Trip Quality Verification vs. Reusing In-Loop `WhisperMLX`
- **Chosen Option:** Use `WhisperMLX` (`mlx-community/whisper-large-v3-turbo`, encoder-decoder autoregressive Transformer) for Module-1 source transcription (`R2`), and Meta `MMSCTC` (`facebook/mms-1b-all`, Wav2Vec2 CTC adapter architecture) for Module-2 D1 round-trip CER defect detection (`R5`, `R6`).
- **Rejected Alternative:** Reusing `WhisperMLX` as both the in-loop transcriber and the post-TTS round-trip evaluator.
- **Reason & Evidence:** Literature evidence (`literature_review.csv`: Yu & Kang, ICML 2026 Workshop; *Careless Whisper*, FAccT 2024) demonstrates that using the same ASR model family for generation/selection and evaluation inflates apparent quality and masks hallucinations on non-speech or degraded synthesis. Using a CTC acoustic model from a disjoint family (`MMSCTC`) eliminates shared inductive bias and provides fast, deterministic frame-level decoding on CPU.

## Decision 2 — Local Config-Driven Model Registry with Subprocess/Lazy Isolation vs. Cloud APIs or Monolithic Loading
- **Chosen Option:** Run all ASR, MT, and TTS inference strictly locally (`R11`, `R12`) behind `ai/registry.py` (`config/models.yaml`), isolating `ChatterboxTTS` in a dedicated Python 3.11 subprocess (`ai/tts/chatterbox_worker.py`) and supporting fast local VITS (`MMSTTS`) plus lazy model loading/unloading.
- **Rejected Alternative:** Calling commercial cloud dubbing/TTS APIs (ElevenLabs, OpenAI) or importing all PyTorch/MLX models simultaneously into a single Python process.
- **Reason & Evidence:** Cloud APIs violate data governance (`DATA_GOVERNANCE.md` §6, `R11`), prevent deterministic seed control for repair comparisons, and hide per-stage latency. Meanwhile, `chatterbox-tts` pins PyTorch 2.6 on Python 3.11 whereas `mlx-whisper` and `transformers` run on Python 3.12 (`.venv`), and the Apple M3 Pro has a strict 18 GB unified memory budget (`RESEARCH_LOG.md` Phase 0b). Subprocess IPC over JSON-lines plus lazy registry lifecycle prevents dependency conflicts and out-of-memory stalls.

## Decision 3 — FastAPI + SQLite + In-Process Background Worker + Immutable Versioned Audio Files vs. Celery/Redis/PostgreSQL or In-Place Overwrites
- **Chosen Option:** Persist job state, segments, quality reports, and repair audit logs in local SQLite (`WAL` mode) with an in-process thread-pool `JobWorker` (`app/worker.py`) and immutable versioned segment files (`seg_012_v1.wav`, `seg_012_v2.wav`).
- **Rejected Alternative:** Deploying external message brokers (`Celery` + `Redis` + `PostgreSQL` in Docker) and overwriting `seg_012.wav` in place during regeneration.
- **Reason & Evidence:** Docker is not installed on the target machine (`RESEARCH_LOG.md` Phase 0) and GPU/MPS model contexts cannot be forked safely across multi-process Celery workers on macOS. An in-process background worker shares the loaded `ModelRegistry` cleanly while returning `HTTP 202` immediately (`R10`). Writing each repair attempt to a new versioned file (`_v1`, `_v2`) makes rollback (`R6`) an atomic pointer swap with zero risk of corrupting the prior audio and preserves before/after artifacts for audit (`R9`, `R11`).

## Decision 4 — Rule-Based Verified Policy (`v0`) in Phase-1 vs. Learned Attribution & Budget Knapsack (`Direction A′`) in Phase-2
- **Chosen Option:** Implement a transparent, deterministic rule-based policy (`quality/policy.py`) in Phase-1 (`content`/`acoustic` flag → `REGENERATE_TTS` with new seed; `translation` flag → `RETRANSLATE` + TTS; max 2 attempts → `HUMAN_REVIEW`; accept only if flag count drops and CER does not worsen), reserving learned stage attribution and compute-budget optimization (`Direction A′`) for Phase-2.
- **Rejected Alternative:** Training or claiming a learned stage-attribution classifier before collecting real pipeline defect distributions.
- **Reason & Evidence:** Fitting a calibrated attribution model (`π_i(g)`) requires ground-truth oracle-substitution defect labels from the full `E1`/`E3` corpus (`PHASE0_VERDICT.md` §4–5). Implementing a deterministic, verified rule-based loop first establishes the end-to-end closed-loop infrastructure (`R5`, `R6`), audit logging, and rollback safety without fabricating unvalidated research claims (`CLAUDE.md` §1, §5).

