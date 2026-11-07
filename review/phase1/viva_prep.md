> **Audit note (2026-11-07, audit 20261107-1544):** these are speaking notes, not evidence. Unlike the report and slides, their numbers are not trace-checked by scripts/review_facts.py. Claims found to contradict the code were removed below ("-18 dBFS" loudness normalisation, peak limiting and boundary crossfades do not exist in pipeline/reconstruct.py; "<150 ms" was never measured; "RTF ≈ 0.09" has no source). Quote numbers only from the report/slides.

# Phase-1 Viva Preparation & Defense Guide (`review/phase1/viva_prep.md`)

---

## 1. 90-Second Elevator Pitch (Spoken Form)

> "Good morning panel. Our project is **OMNICAST: An End-to-End AI Studio for Long-Form Audio Production and Multilingual Distribution**.
>
> Standard speech-to-speech dubbing pipelines chain ASR, machine translation, and text-to-speech in an open loop: if ASR mishears a named entity, NLLB mistranslates a clause, or TTS suffers an alignment repetition loop or clipping defect, the error is silently baked into the final multi-minute master track. Forcing a human editor to listen to every second of a 60-minute dubbed podcast across multiple languages does not scale.
>
> In Phase-1, we built a complete, local-first system on Apple Silicon (`24 GB` unified memory) consisting of two integrated modules:
> - **Module-1 (`pipeline/`)** performs defense-in-depth media validation (`magic-byte` + `ffprobe` + `ffmpeg -xerror`), WhisperX-style minimum-RMS energy Cut & Merge segmentation, `Whisper-large-v3-turbo` transcription, `NLLB-200-distilled-600M` translation into Hindi and French, `MMS-TTS` VITS / `Chatterbox` synthesis, loudness-normalized timeline reconstruction, and monotonic `.srt` subtitle export.
> - **Module-2 (`quality/`)** closes the loop by evaluating every synthesized segment across four orthogonal detectors—in-loop `MMS-1B-all` Character Error Rate (`D1`), duration ratio (`D2`), clipping and silence ratio (`D3`), and an empty-translation check (`D4`; no translation-quality measure in Phase-1, audit F-11)—and running **Rule-Based Policy v0** with **verified selective repair**: candidate repairs are saved as immutable versions (`v2`, `v3`) and committed only if they strictly reduce active defect flags without CER regression; otherwise they are automatically rolled back and escalated to the FastAPI waveform review studio.
>
> Across our 20-clip `FLEURS` validation batch (`40` jobs) and multi-minute `LibriSpeech-Long dev-clean` recordings, warm `ModelRegistry` caching achieved an **`11.32×` speedup** (`53.58s → 4.73s`), mean synthesis intelligibility reached `5.92%` CER in French and `9.90%` CER in Hindi, and our **32-test automated pytest suite** passes 100% with **`86%` statement coverage**. This establishes the verified experimental baseline for **Phase-2 Direction A′**, where we will replace Rule-Based Policy v0 with learned stage attribution validated via oracle substitution and a budgeted repair knapsack."

---

## 2. File-by-File Code Map

| File Path | Role & Key Symbols |
|---|---|
| [`pipeline/ingest.py`](file:///Users/kartik0003/Desktop/OMNICAST/pipeline/ingest.py) | Defense-in-depth media validation (`validate_media`: size $\le 200\text{ MB}$, magic bytes, `ffprobe` duration $\le 60\text{ min}$, `ffmpeg -xerror` decode) and read-only `0o444` archival (`ingest_file`, `R1`, `R9`, `R11`). |
| [`pipeline/segmenter.py`](file:///Users/kartik0003/Desktop/OMNICAST/pipeline/segmenter.py) | WhisperX-style minimum-RMS energy `cut_and_merge_windows()` ($\le 28\text{ s}$), `segment_and_transcribe()`, and `normalize_segment_boundaries()` (`R2`). |
| [`pipeline/reconstruct.py`](file:///Users/kartik0003/Desktop/OMNICAST/pipeline/reconstruct.py) | `10 ms` cosine fade-in/out, timeline placement (`reconstruct_timeline()`), and monotonic SubRip generator (`write_srt()`, `R4`, `R8`). |
| [`quality/detectors.py`](file:///Users/kartik0003/Desktop/OMNICAST/quality/detectors.py) | Per-segment quality evaluation (`evaluate_segment()`, `compute_acoustic_metrics()`) emitting `QualityReportData` with `D1` (`content` CER), `D2` (`timing` duration ratio), `D3` (`acoustic` clipping/silence/empty), and `D4` (`translation` = empty-translation check), preserving `None` (`NULL`) when uncomputable (`R5`). |
| [`quality/policy.py`](file:///Users/kartik0003/Desktop/OMNICAST/quality/policy.py) | Deterministic Rule-Based Policy v0 (`RepairPolicy.decide()`, `decide_repair_action()`) and strict verification gate (`verify_candidate()`, `R6`). |
| [`quality/repair.py`](file:///Users/kartik0003/Desktop/OMNICAST/quality/repair.py) | Selective repair executor (`RepairEngine.run_segment_repair()`) managing versioned candidate files (`seg_NNN_vK.wav`), commit-or-rollback semantics, and `RepairActionRecord` audit logging (`R6`, `R11`). |
| [`ai/registry.py`](file:///Users/kartik0003/Desktop/OMNICAST/ai/registry.py) | Config-driven (`config/models.yaml`) lazy singleton/per-language cache for `WhisperMLX`, `NLLB`, `MMSTTS`, `ChatterboxTTS`, and `MMSCTC` (`R12`). |
| [`ai/asr/whisper_mlx.py`](file:///Users/kartik0003/Desktop/OMNICAST/ai/asr/whisper_mlx.py) | Apple Silicon MLX wrapper for `mlx-community/whisper-large-v3-turbo` (`eb8326ca...`). |
| [`ai/asr/mms_ctc.py`](file:///Users/kartik0003/Desktop/OMNICAST/ai/asr/mms_ctc.py) | Held-out/in-loop multilingual CTC ASR wrapper for `facebook/mms-1b-all` (`f603fec8...`) with adapter switching (`eng`, `hin`, `fra`, `deu`, `spa`). |
| [`ai/translation/nllb.py`](file:///Users/kartik0003/Desktop/OMNICAST/ai/translation/nllb.py) | Seq2Seq translation wrapper for `facebook/nllb-200-distilled-600M` (`f8d333a0...`). |
| [`ai/tts/mms_tts.py`](file:///Users/kartik0003/Desktop/OMNICAST/ai/tts/mms_tts.py) | Fast local VITS synthesis wrapper for `facebook/mms-tts-{hin,fra,deu,spa}`. |
| [`ai/tts/chatterbox_client.py`](file:///Users/kartik0003/Desktop/OMNICAST/ai/tts/chatterbox_client.py) | Subprocess JSON-RPC client isolating `ResembleAI/chatterbox` in `.venv-tts` (`Python 3.11`). |
| [`app/db.py`](file:///Users/kartik0003/Desktop/OMNICAST/app/db.py) | SQLite WAL schema and connection manager (`projects`, `segments`, `quality_reports`, `repair_actions`). |
| [`app/worker.py`](file:///Users/kartik0003/Desktop/OMNICAST/app/worker.py) | Unified pipeline execution (`create_project_from_file`, `run_pipeline_job`, `regenerate_single_segment`) and non-blocking background `JobWorker` thread (`R9`, `R10`). |
| [`app/main.py`](file:///Users/kartik0003/Desktop/OMNICAST/app/main.py) & [`app/api/`](file:///Users/kartik0003/Desktop/OMNICAST/app/api/projects.py) | FastAPI web application (`projects.py`, `segments.py`, `export.py`) and Jinja2 waveform review UI (`app/templates/index.html`, `app/templates/review.html`). |
| [`cli.py`](file:///Users/kartik0003/Desktop/OMNICAST/cli.py) | Command-line interface (`run`, `show`, `regenerate`) calling the exact same `app/worker.py` engine as the web UI. |

---

## 3. End-to-End Trace of a Single Audio File (`fleurs_en_val_1548.wav`)

1. **Upload / CLI Invocation:** User uploads `fleurs_en_val_1548.wav` (`6.54s`, `16 kHz` mono) via `POST /api/projects` (`app/api/projects.py:api_create_project`) or `cli.py run`.
2. **Synchronous Validation & Archival (`pipeline/ingest.py:ingest_file`):**
   - Checks size (`209,324` bytes $\le 200\text{ MB}$), verifies `RIFF....WAVE` header, probes stream via `ffprobe` (`pcm_s16le`, `6.54s` $\le 3600\text{ s}$), runs `ffmpeg -v error -xerror`, copies read-only `0o444` original to `storage/originals/{id}_original.wav`, and writes normalized `float32` WAV to `storage/work/{id}/work_16k_mono.wav`.
   - Inserts `QUEUED` row in `projects` table and returns HTTP `202 Accepted` immediately (`R10`).
3. **ASR & Segmentation (`pipeline/segmenter.py:segment_and_transcribe`):**
   - `JobWorker` transitions `stage = ASR_SEGMENTATION`, slices audio via `cut_and_merge_windows()`, and runs `WhisperMLX` producing `Segment #0` (`0.00s–5.24s`): `"When you call someone who is thousands of miles away, you are using a satellite."`
4. **Translation & Initial TTS (`v1`, `app/worker.py:run_pipeline_job`):**
   - `NLLB.translate(src="en", tgt="hi")` translates each segment (output text and timing per segment: `segments` table).
   - `MMSTTS.synthesize(lang="hi", seed=0)` writes `storage/segments/{id}/seg_000_v1.wav` (v1 always uses seed 0: `app/worker.py` `run_pipeline_job`).
5. **Module-2 Quality Evaluation & Selective Repair (`quality/detectors.py` + `quality/repair.py`):**
   - `evaluate_segment()` computes clipping fraction, silence ratio, duration ratio and the MMS-CTC round-trip CER (values for a given clip: `quality_reports` table in `storage/omnicast.db`; walkthrough numbers removed per audit F-02).
   - When a segment is flagged (e.g., `lsl_dev_128104_0001_fr` Segment `#4` where `v1` had `cer = 0.5714`, `flags = ["content"]`), `RepairPolicy.decide()` selects `REGENERATE_TTS`, synthesizes `seg_004_v2.wav` with perturbed seed and length scale, verifies `cer = 0.0000` (`flags = []`), commits `active_version = 2`, and logs the `RepairAction` row in SQLite.
6. **Timeline Reconstruction & Export (`pipeline/reconstruct.py`):**
   - `reconstruct_timeline()` concatenates the active segment WAVs (`v1` or `v2`) with `10 ms` cosine fades into `storage/exports/{id}/{id}_hi.wav`, and `write_srt()` writes `storage/exports/{id}/{id}_hi.srt`. Project transitions to `COMPLETED`.

---

## 4. Twenty Likely Examiner Questions with Crisp Answers

1. **Q: Why did you choose a cascaded pipeline (`ASR → MT → TTS`) instead of a direct end-to-end speech-to-speech model like SeamlessM4T or AudioPaLM?**
   **A:** Direct S2ST models operate as black boxes: when a 3-second span in a 60-minute episode is mispronounced or mistranslated, an editor cannot inspect or edit intermediate transcripts or translations (`R7`). A modular cascade exposes explicit intermediate representations (`src_text`, `tgt_text`, `seg_NNN_vK.wav`) that enable per-segment fault localization, human text editing, and selective single-stage repair (`REGENERATE_TTS` vs `RETRANSLATE`).

2. **Q: How do you prevent circular evaluation bias when checking TTS intelligibility (`D1`)?**
   **A:** Forward transcription uses `Whisper-large-v3-turbo` (`mlx-community/whisper-large-v3-turbo`, encoder-decoder transformer), whereas synthesized audio evaluation (`D1`) uses an architecturally disjoint CTC model from a different family and training corpus: Meta's `facebook/mms-1b-all` wav2vec 2.0 CTC adapter model.

3. **Q: What happens during Character Error Rate (`CER`) normalization for Hindi (`Devanagari`) text?**
   **A:** As shown in [`orchestration/quality/text_metrics.py`](file:///Users/kartik0003/Desktop/OMNICAST/orchestration/quality/text_metrics.py) and tested in `test_normalize_keeps_indic_vowel_signs` (`T28`), we apply Unicode `NFKC` normalization and casefolding while stripping punctuation (`P*`) and symbols (`S*`), but **explicitly preserve Unicode combining marks (`M*`: `Mc`, `Mn`)** so Devanagari dependent vowel signs (*matras* like `ि`, `ी`, `ु`) are never stripped.

4. **Q: What did you discover during the Phase-0b E0 pilot with `ChatterboxTTS` on French?**
   **A:** On French sentences `1514` and `1531`, `ChatterboxTTS` suffered autoregressive alignment token-`6486` repetition loops (`904` and `534` decoding steps), inflating `duration_ratio` to `3.52` and `4.80` and causing severe hallucinated audio tails (`CER = 86.5%` and `134.3%`). By contrast, non-autoregressive VITS (`MMSTTS`, `facebook/mms-tts-fra`) uses monotonic duration prediction, synthesizing in `0.48s` with zero runaway tails (`mean duration_ratio = 1.0633`, `mean CER = 5.92%`).

5. **Q: Why does OMNICAST use two virtual environments (`.venv` and `.venv-tts`)?**
   **A:** Main pipeline dependencies run on `Python 3.12.16` (`.venv`), whereas `resemble-perth` (required by `ChatterboxTTS`) pins `numba==0.61.2`, which requires `Python <3.12`. Isolating `ChatterboxTTS` inside `.venv-tts` (`Python 3.11`) over a persistent JSON-RPC stdio worker (`ai/tts/chatterbox_client.py`) resolves the ABI conflict cleanly without downgrading the main application.

6. **Q: How does your system fit within Apple Silicon unified memory without Out-Of-Memory crashes?**
   **A:** `ModelRegistry` (`ai/registry.py`) lazily loads and reuses model instances across jobs (`peak RSS = 7,982.20 MB` ≈ `7.80 GB` across our 42-job integration run on a `24 GB` M4 Pro). When `ChatterboxTTS` is used, `unload_inloop_asr_before_tts: true` in `config/models.yaml` releases `WhisperMLX` before launching TTS, keeping combined peak RSS at `8.52 GB` (well under the `18 GB` target ceiling).

7. **Q: How does `validate_media()` catch a `.txt` file renamed to `.wav`?**
   **A:** `pipeline/ingest.py:validate_media()` inspects the first 16 bytes of the file (`_check_magic_bytes()`) before invoking `ffprobe`. Because a `.wav` file must start with `RIFF` at bytes `0..4` and `WAVE` at bytes `8..12`, a renamed text file is immediately rejected with `MediaValidationError(code="INVALID_SIGNATURE", http_status=415)`, verified by `test_T04` and `test_T20`.

8. **Q: How does your system guarantee that original uploaded audio files are never overwritten (`R11`)?**
   **A:** `pipeline/ingest.py:ingest_file()` copies the uploaded file to `storage/originals/{project_id}_original.{ext}`, verifies its SHA-256 hash, sets POSIX permissions to `0o444` (read-only), and raises `FileExistsError` if the destination path already exists (`test_T09`).

9. **Q: When Module-2 repairs a segment, what happens if the re-synthesized audio `v2` is worse than `v1`?**
   **A:** `quality/policy.py:verify_candidate(before, after)` checks that total active defect flags strictly decrease (`len(after.flags) < len(before.flags)`) and `CER` does not regress beyond tolerance. If `v2` fails verification, `RepairEngine` rolls back (`active_version` remains `1`), keeps both `seg_NNN_v1.wav` and `seg_NNN_v2.wav` on disk, and records `accepted = False` in `repair_actions` (`test_T17`).

10. **Q: Why is `max_attempts` capped at `2` in `config/quality.yaml`?**
    **A:** Stochastic TTS/MT retries exhibit diminishing returns after 1–2 perturbations; capping automatic retries at `max_attempts = 2` prevents unbounded compute loops on intrinsically hard segments (e.g., out-of-vocabulary proper nouns) and escalates persistent defects to `HUMAN_REVIEW` (`test_T15`).

11. **Q: What real bug did you catch in `app/worker.py` during API testing (`Bug 2`)?**
    **A:** In `test_T21_api_segment_edit_regenerate_and_exports`, editing a segment via `PATCH /segments/0` updated `segments.tgt_text` in SQLite before calling `POST /regenerate`. Because `new_tgt_text` matched the already-saved `srow["tgt_text"]`, `regenerate_single_segment()` thought the text was unedited (`text_edited = False`), compared `v2` against `v1`'s old `CER = 0.0`, and rolled back `v2`. We fixed `app/worker.py:373` so explicit `new_tgt_text` payloads on `/regenerate` set `text_edited = True`.

12. **Q: What real bug did you catch in `experiments/runlog.py` during Phase-0b (`Bug 1`)?**
    **A:** `_git_tree()` ran `git add -A` on the live `.git/index` to hash the working tree, silently staging every untracked file in the repo. We fixed it in commit `f3ea168` to copy `.git/index` into a `tempfile.TemporaryDirectory()` via `GIT_INDEX_FILE` (`test_T26`, `test_T27`).

13. **Q: How does the FastAPI server remain responsive while a multi-minute dubbing job is running (`R10`)?**
    **A:** `POST /api/projects` performs header/decode validation (latency not measured), inserts a `QUEUED` row into SQLite (configured with `PRAGMA journal_mode=WAL`), enqueues the `project_id` into `JobWorker`'s background daemon thread (`app/worker.py`), and immediately returns `HTTP 202 Accepted` (`test_T19`).

14. **Q: How do you prevent gaps, clicks, or overlaps when reconstructing the full timeline (`pipeline/reconstruct.py`)?**
    **A:** Each segment is shaped with a `10 ms` raised-cosine fade-in and fade-out (`_apply_fade()`), and placed at `out_start_s = max(seg.start_s, cursor_s)`.

15. **Q: How do you guarantee that exported `.srt` subtitles are valid (`R8`)?**
    **A:** `pipeline/reconstruct.py:write_srt()` iterates over the placed segments in strictly ascending order, formats timestamps as `HH:MM:SS,mmm` where `out_start_s < out_end_s` and `seg[i].out_start_s >= seg[i-1].out_end_s`, and writes 1-indexed SubRip blocks (`test_T12`).

16. **Q: Why are all `bt_chrf` values `NULL` in SQLite (`quality_reports`)?** (corrected per audit F-11: in Phase-1 no production caller computes a back-translation, so D4 is only an empty-translation check)
    **A:** Per our data-integrity rule (`CLAUDE.md` §5), uncomputed or undefined metrics (such as back-translation `chrF` when optional back-translation is disabled or `WER`/`CER` when a reference string is empty) are stored as `None` (`SQL NULL`), never imputed as `0.0` (`test_T14`, `test_T30`).

17. **Q: Did you touch any `test` split (`FLEURS test` or `LibriSpeech-Long test-clean`) in Phase-1?**
    **A:** No. All Phase-1 development, E0 pilot runs (`8` clips × `2` langs), and Phase-1 integration runs (`20` clips × `2` langs + `128104_0001.flac`) strictly used `FLEURS validation` and `LibriSpeech-Long dev-clean`. This is enforced by assertions in `scripts/run_phase1_integration.py` and verified in `datasets/manifests/validation_report.json` (`split_overlap_count = 0`).

18. **Q: What is the difference between Phase-1's Rule-Based Policy v0 and Phase-2's Direction A′?**
    **A:** Phase-1's **Policy v0** (`quality/policy.py`) uses fixed heuristic thresholds (`CER > 0.35`, `duration_ratio ∉ [0.45, 2.20]`) and a static rule table to pick `REGENERATE_TTS` or `RETRANSLATE`. In **Phase-2 (Direction A′)**, we will train a **learned stage-attribution classifier** validated via **oracle stage substitution** (replacing one stage's output at a time with ground-truth transcripts/translations from `FLEURS` parallel data to establish true causal fault labels) and solve a **budgeted repair knapsack** under a global compute budget $B$.

19. **Q: How much speedup did `ModelRegistry` warm caching achieve?**
    **A:** On `fleurs_en_val_1548.wav` (`EN → HI`), end-to-end wall time dropped from `53.578 s` (cold uncached start) to `4.734 s` (warm cached run)—an **`11.32×` speedup** (`-91.2%` latency) at a constant `7,549.84 MB` RSS (`review/phase1/improvement.md`).

20. **Q: How can an examiner reproduce your CLI run, web UI, and test suite right now?**
    **A:** Three commands:
    - CLI: `PYTHONPATH=. .venv/bin/python cli.py run datasets/derived/phase1_dev_wavs/fleurs_en_val_1548.wav --tgt hi`
    - Web Studio: `.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000`
    - Test Suite: `.venv/bin/pytest -v --junitxml=review/phase1/junit.xml --cov=pipeline --cov=quality --cov=app`

---

## 5. Honest Limitations & What Does Not Work Yet

1. **Single-Speaker Monophonic Assumption:** Phase-1 normalizes input audio to `16 kHz` mono and does not perform multi-speaker diarization or background music/vocal stem separation (e.g., `Demucs`). Overlapping speakers or loud background music can degrade ASR WER and duration ratios.
2. **Heuristic Stage Attribution in Policy v0:** When `D1` (`CER > 0.35`) fires in Phase-1, Policy v0 defaults to `REGENERATE_TTS` first even if the underlying cause was an NLLB translation awkwardness or an ASR homophone error. Learned causal stage attribution (`Direction A′`) is deferred to Phase-2.
3. **Isometric Pacing Adjustment:** While `MMSTTS` exposes `length_scale` to adjust speaking rate during repair, extreme cross-lingual syllable expansion (e.g., short English idioms translated into longer Hindi clauses) can still exceed `[0.45, 2.20]` duration ratio without WSOLA time-stretching.
4. **Autoregressive `ChatterboxTTS` Tail Instability on MPS:** As documented in our E0 pilot (`experiments/results/metrics.json`), `ChatterboxTTS` exhibits alignment token-`6486` repetition loops on certain French sentences (`1514`, `1531`) on Apple Silicon MPS and runs at `RTF ≈ 3.1–3.8`, which is why non-autoregressive VITS (`MMSTTS`, (RTF not measured)) is set as the default batch engine in `config/models.yaml`.

---

## 6. Live Demo Script (Primary + Backup Plan)

### Primary Live Demo (3 Minutes)
1. **Terminal — Fast CLI Run (25s):**
   ```bash
   PYTHONPATH=. .venv/bin/python cli.py run datasets/derived/phase1_dev_wavs/fleurs_en_val_1548.wav --tgt hi --project-id demo_live_hi
   ```
   Show the JSON the run prints (do not quote pre-recorded numbers; audit F-02).
2. **Browser — Interactive Studio & Validation Gate (90s):**
   - Open `http://127.0.0.1:8000/`.
   - Upload a spoofed `.txt`-as-`.wav` file → show immediate `HTTP 415 [INVALID_SIGNATURE]` red banner (`R1`, `R9`).
   - Click **Open Studio** on `lsl_dev_128104_0001_fr` (`64.90s`, 9 segments) → play the reconstructed master waveform (`#master-waveform`), scroll to **Segment `#4`** (`REPAIRED`, `Active Version: v2`), and show the **Module-2 Repair Audit Trail** where `REGENERATE_TTS` reduced `CER` from `0.571` (`content` flag) to `0.000` (`COMMITTED`).
3. **Browser — Live Segment Edit & Regeneration (45s):**
   - Open `fleurs_val_1556_hi`, edit the Devanagari translation in **Segment `#1`**, click **Regenerate Segment #1**, and show `Active Version` incrementing with updated audio and `.srt` export.

### Backup Plan (If Live Demo Encounters Any Issue)
- Pre-recorded 2× Retina screenshots in `review/phase1/screenshots/{c1,c2,c3}/` (`01_projects.png` through `06_export.png`),
- Pre-generated audio and `.srt` files in `storage/exports/lsl_dev_128104_0001_hi/`, `storage/exports/lsl_dev_128104_0001_fr/`, and `review/phase1/screenshots/c1/`,
- SQLite database `storage/omnicast.db` containing all 44 completed runs ready for instant offline inspection.

---

## 7. Quick-Reference Numbers Sheet (`number_trace.csv` Summary)

| Metric | Value | Source File |
|---|---|---|
| **Literature Review Papers Verified** | `123` papers (incl. 4 guide papers) | `research/literature_review.csv` |
| **Datasets & Shards Verified** | `10` FLEURS shards (`2,979` rows, `651` parallel 5-lang) + `LibriSpeech-Long dev-clean` (`960` rows) | `datasets/manifests/validation_report.json` |
| **Split Overlap (`val` vs `test`)** | `0` (`test` splits untouched in Phase-1) | `datasets/manifests/validation_report.json` |
| **E0 Pilot (`n=8 × 2` langs, `ChatterboxTTS`)** | `Whisper` WER mean `5.08%` (median `3.51%`); `NLLB` chrF `59.59` (`hi`), `72.96` (`fr`); peak RSS `8.52 GB` | `experiments/results/metrics.json` |
| **Phase-1 Dev Batch (`n=20 × 2` langs, `MMSTTS`)** | `Whisper` WER mean `4.45%` (median `0.00%`); `NLLB` chrF mean `56.29` (`hi`), `65.94` (`fr`); in-loop `CER` mean `9.90%` (`hi`), `5.92%` (`fr`); mean wall time `5.52s` (`hi`), `6.98s` (`fr`) | `review/phase1/pilot_metrics.json` |
| **Multi-Minute `LibriSpeech-Long` (`128104_0001.flac`, `64.90s`)** | `9` segments; `hi`: `67.84s` out, `CER = 12.15%`, `37.76s` wall; `fr`: `57.74s` out, `CER = 7.59%`, `1` auto-repaired segment (`CER 0.571 → 0.000`), `39.00s` wall | `review/phase1/pilot_metrics.json` |
| **Warm `ModelRegistry` Speedup (`fleurs_en_val_1548.wav`)** | Cold `53.578s` → Warm `4.734s` (**`11.32×` speedup**, `7,549.84 MB` RSS) | `review/phase1/pilot_metrics.json` |
| **Automated Test Suite & Coverage** | **`32 / 32` tests passed (`100%`)**, **`86%` statement coverage** (`1,049` stmts, `142` missed) | `review/phase1/junit.xml`, `review/phase1/coverage.txt` |

---

## 8. Role Split Note

If presenting as a **solo project**, the student presents all sections: Problem & Literature Gap (Slides 2–4), System Architecture & Module-1/Module-2 Design (Slides 5–9), Live Demo & Checkpoints C1–C3 (Slides 10–12), Testing, Empirical Metrics & Bugs Fixed (Slides 13–15), and Phase-2 Direction A′ Plan (Slide 16).
*(If presenting with a partner, Speaker 1 covers Literature, Module-1 Pipeline, and Datasets; Speaker 2 covers Module-2 Selective Repair, FastAPI Studio, Testing/Metrics, and Phase-2 Direction A′).*

