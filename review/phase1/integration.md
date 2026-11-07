# Module-1 & Module-2 Integration (`pipeline/` ↔ `quality/` ↔ `app/`)

## 1. Architectural Connection Between Module-1 and Module-2

OMNICAST separates **media generation (Module-1, `pipeline/`)** from **closed-loop quality verification and selective repair (Module-2, `quality/`)** across three explicit, typed data contracts persisted in SQLite (`storage/omnicast.db`, WAL mode) and versioned filesystem directories (`storage/segments/{project_id}/`):

1. **`SegmentRecord` (`pipeline/segmenter.py` → `segments` table):**
   Produced by Module-1 during ASR + energy-aware Cut & Merge segmentation (`R2`) and initial NLLB-200 translation + VITS/Chatterbox TTS synthesis (`R3`, `R4`).
   - Key fields: `project_id`, `idx`, `start_s`, `end_s`, `src_text`, `tgt_text`, `src_wav_path`, `active_version` (starts at `1`), `active_audio_path` (`seg_{idx:04d}_v1.wav`), `status` (`SYNTHESIZED`).

2. **`QualityReport` (`quality/detectors.py` → `quality_reports` table, Data Store `D2`):**
   Produced by Module-2's `evaluate_segment_quality()` (`R6`) for every synthesized audio candidate `seg_{idx:04d}_v{k}.wav`.
   - Computes 4 orthogonal signals without ground-truth human references:
     - **Signal (`signal`):** `empty_audio` (`duration < 0.05s` or `RMS < 1e-4`), `clipping_fraction` (fraction of samples with `|x| >= 0.999`, threshold `0.005`), and `silence_ratio` (20 ms frame RMS below `-40 dBFS`, threshold `0.65`).
     - **Timing (`timing`):** `duration_ratio = gen_duration_s / src_duration_s` flagged outside `[0.55, 1.55]`.
     - **Content (`content`):** In-loop ASR (`facebook/mms-1b-all` for `hi`/`fr`/`de`/`es` or `WhisperMLX` for `en`) transcribes `seg_{idx:04d}_v{k}.wav` and computes script-safe Character Error Rate (`cer`, NFKC + casefold + keep Indic vowel signs `Mc`/`Mn`) against `tgt_text` (threshold `0.35`).
     - **Translation (`translation`):** Back-translation `chrF` (`bt_chrf`) when back-translation is enabled (`NULL` when skipped to avoid false imputation).
   - Emits deterministic defect flags (`flags_json`: subset of `["signal", "timing", "content", "translation"]`).

3. **`RepairAction` (`quality/policy.py` + `quality/repair.py` → `repair_actions` table, Data Store `D4`):**
   Produced by Module-2's `decide_repair_action()` (`R7`) and `execute_verified_repair()` (`R8`).
   - Maps `(flags, attempt, max_attempts=2)` deterministically to `ACCEPT`, `RETRY_TTS` (with perturbed deterministic seed `100 + idx*10 + attempt` and adjusted speaking-rate `length_scale`), `RETRANSLATE_AND_TTS` (tighter beam/length penalty + re-synthesis), or `HUMAN_REVIEW`.
   - Synthesizes candidate `seg_{idx:04d}_v2.wav` **without overwriting `seg_{idx:04d}_v1.wav`**, evaluates `after = evaluate_segment_quality(v2)`, and runs `is_repair_improved(before, after)`:
     - **Commit (`accepted = True`):** `active_version` advances to `2` (`active_audio_path = seg_{idx:04d}_v2.wav`).
     - **Rollback (`accepted = False`):** `active_version` remains `1` (`active_audio_path = seg_{idx:04d}_v1.wav`), while `seg_{idx:04d}_v2.wav` and the `RepairAction` row remain on disk and in SQLite for full auditability.

4. **Timeline Reconstruction Hand-off (`pipeline/reconstruct.py`):**
   Once Module-2 finishes evaluating and selectively repairing all segments, `app/worker.py:_rebuild_project_exports()` queries `SELECT active_audio_path FROM segments WHERE project_id = ? ORDER BY idx ASC` and passes the active audio files (`v1` or `v2`) to `reconstruct_timeline()` and `write_srt()` (`R5`), producing the master dubbed WAV (`storage/exports/{id}/{id}_{lang}.wav`) and monotonically aligned SRT (`storage/exports/{id}/{id}_{lang}.srt`).

---

## 2. End-to-End Walkthrough on a Real Clip (`fleurs_en_val_1548.wav`, `EN → HI`)

1. **Ingest (`pipeline/ingest.py:ingest_file`):**
   - Input: `datasets/derived/phase1_dev_wavs/fleurs_en_val_1548.wav` (`6.540s`, `16000 Hz`, mono, SHA-256 `048169439c0328b7...`).
   - Copies read-only original (`chmod 0o444`) to `storage/originals/c1_fleurs1548_hi_original.wav` (`R11`) and normalizes working PCM WAV to `storage/work/c1_fleurs1548_hi/work_16k_mono.wav` (`R1`).
2. **ASR & Segmentation (`pipeline/segmenter.py:segment_and_transcribe`):**
   - `WhisperMLX` (`mlx-community/whisper-large-v3-turbo`) transcribes segment `#0` (`0.00s–5.24s`): `"When you call someone who is thousands of miles away, you are using a satellite."` (`WER = 0.000`).
3. **Translation & Initial TTS (`v1`, `app/worker.py`):**
   - `NLLB` (`facebook/nllb-200-distilled-600M`, `eng_Latn → hin_Deva`) translates in `0.62s`: `"जब आप हजारों मील दूर किसी को बुलाते हैं, तो आप एक उपग्रह का उपयोग कर रहे हैं।"` (`chrF = 44.3`).
   - `MMSTTS` (`facebook/mms-tts-hin`) synthesizes `storage/segments/c1_fleurs1548_hi/seg_0000_v1.wav` in `0.73s` (`gen_duration_s = 7.808s`).
4. **Module-2 Quality Detection & Policy (`quality/detectors.py`, `quality/policy.py`):**
   - `evaluate_segment_quality()` measures `clipping_fraction = 0.0`, `silence_ratio = 0.2179`, `duration_ratio = 7.808 / 5.240 = 1.4901` (within `[0.55, 1.55]`), and in-loop `MMSCTC` (`facebook/mms-1b-all`, `hin`) transcribes `seg_0000_v1.wav` yielding `cer = 0.0364` (`3.64%` <= `0.35`).
   - `flags = []` → `decide_repair_action()` returns `ACCEPT` (`status = ACCEPTED`, `active_version = 1`).
5. **Reconstruction & Export (`pipeline/reconstruct.py`):**
   - `reconstruct_timeline()` normalizes segment loudness to `-18 dBFS` RMS, applies 10 ms raised-cosine fades, and writes `storage/exports/c1_fleurs1548_hi/c1_fleurs1548_hi_hi.wav` (`7.808s`) and `c1_fleurs1548_hi_hi.srt`.

---

## 3. What Broke During Integration & How It Was Fixed

During integration testing of the interactive web review loop (`tests/api/test_api_endpoints.py::test_T21_api_segment_edit_regenerate_and_exports`), a real integration bug (**Bug 2** in `review/phase1/bugs.md`) surfaced at the boundary between the FastAPI `PATCH` endpoint (`app/api/segments.py`) and Module-2's verification check in `app/worker.py:regenerate_single_segment()`:
- **Failure:** The UI workflow first saves edited segment text via `PATCH /api/projects/{id}/segments/{idx}` (updating `segments.tgt_text` in SQLite) and then calls `POST /api/projects/{id}/segments/{idx}/regenerate` with the same edited text. Because `srow["tgt_text"]` already matched `new_tgt_text`, `regenerate_single_segment()` assumed the text had *not* been edited (`text_edited = False`), evaluated the new audio `v2` against `v1`'s pre-edit `cer = 0.0`, and rejected `v2` (`active_version` stayed `1`).
- **Fix:** Updated `app/worker.py:373` so that any explicit `new_tgt_text` passed to `regenerate_single_segment()` marks `text_edited = True`, committing `v2` whenever `not cand_report.is_flagged` and immediately rebuilding the project's master WAV and SRT exports.

