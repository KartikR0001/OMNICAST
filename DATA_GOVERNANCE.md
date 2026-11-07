# Data Governance

Applies to all research data, production user media and generated outputs in OMNICAST.

## 1. Data classes (never mixed)

| Class | What | Where | May be used as evidence? |
|---|---|---|---|
| **Research data** | Real human-recorded speech with original annotations from verified datasets | `data/raw/<dataset>/…` (git-ignored) | Yes; this is the only source of ground truth |
| **Experimental outputs** | Audio, text and scores produced by OMNICAST models during experiments | `experiments/results/<run_id>/` | Yes, but as *system outputs*, never as ground truth |
| **Production media** | User uploads and their generated outputs | App storage (S3-compatible / local), per-user | No; never enters research pipelines without explicit consent |
| **Test fixtures** | Artificial signals (sine, noise, silence) for unit tests only | `*/tests/fixtures/` | **No.** They are never registered in `datasets/registry` or manifests |

Model predictions (ASR transcripts, MT output, diarization, quality scores) are **pseudo-labels** with provenance, not annotations. Ground-truth labels come only from:
- dataset gold annotations, or
- controlled oracle-substitution re-runs (PHASE0_VERDICT §5.2), or
- human ratings collected under a documented consent protocol.

## 2. Acquisition rules
- Data is downloaded only from the official sources recorded in `datasets/registry/dataset_feasibility.csv`. Remote dataset revisions are pinned.
- Every download is appended to `datasets/registry/acquisition_log.jsonl` with:
  - URL, release, UTC timestamp and size
  - our SHA-256
  - the publisher checksum and whether it matched
- On a checksum mismatch, the file is deleted and the run fails.
- Archives are extracted with a path-traversal check (no absolute paths, no links).
- Every audio file is fully decoded during validation (`datasets/validation/build_manifests.py`). Missing metadata stays NULL and is counted in `datasets/manifests/validation_report.json`.

## 3. Splits and leakage
- Official splits only. FLEURS `validation` is used for calibration and pilots; FLEURS `test` and LibriSpeech-Long `test-*` are untouched until final evaluation.
- No threshold, prompt or hyper-parameter is chosen using test data.
- Git history: commits before `83c6923` (audit fix F-08) contain test-split rows with transcript columns in `datasets/manifests/fleurs.csv`, `fleurs_parallel.csv` and `librispeech_long.csv` (FLEURS test transcripts among them). Both datasets are public (CC BY 4.0); no tuning or evaluation used these rows. History is not rewritten — the commits are kept so the audit trail and the hashes cited in `ERRATA.md` stay valid. Since `83c6923`, test rows exist only in `datasets/manifests/locked/` (ids, paths, checksums).
- Split overlap (speakers, sentence IDs) is measured and recorded in the validation report.
- TTS speaker prompts carry provenance (dataset, split, speaker and chapter where available).
- Known contamination risk: FLoRes sentences may be in the pretraining data of MT/LLM models. This is reported as a limitation.

## 4. Licences and redistribution
- Dataset licences are recorded per dataset. **BLOCKED** datasets (VoxConverse, IndicVoices-R) are not downloaded.
- Raw audio is never committed to git or redistributed. Manifests (text and metadata from CC BY 4.0 sources) are committed with attribution in `DATASET_CARDS.md`.
- Generated audio from non-commercially licensed models (e.g. XTTS-v2, which restricts outputs) is research-only.

## 5. Voice cloning and consent
- Voice prompts in research come only from consented, licensed read-speech corpora (FLEURS, LibriTTS-R). Generated speech is never presented as a real recording.
- In the application, voice cloning requires a recorded consent statement from the voice owner. Consent records are stored with the voice profile; cloning without one is blocked.
- No speaker is ever identified as a real-world person.

## 6. External services
- No research or user audio is sent to an external model API. All pilots run locally.

## 7. Retention
- Raw datasets are kept for the duration of the project and deleted on request or at project end, unless the licence permits archiving.
- Experimental runs are immutable and retained until the paper's artifact release.
- User media follows the retention policy set in the app's settings (Phase 17).
