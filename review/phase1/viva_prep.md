> **Generated file — do not edit by hand.** Written by `scripts/build_viva_prep.py` from the same evidence as the report. Every number below is re-found in its source file at build time by the guard in `scripts/review_facts.py` (trace rows: `review/phase1/number_trace.csv`). Speaking notes only: when in doubt, quote the report or slides.

# Phase-1 viva preparation (`review/phase1/viva_prep.md`)

## 1. Elevator pitch (spoken)

> "OMNICAST is a local AI studio that turns long-form English audio into Hindi and French (and, by configuration, German and Spanish).
>
> A cascaded ASR → MT → TTS pipeline runs open-loop: one bad segment — an ASR error, an over-long translation, a TTS repetition loop — is stitched silently into the output. In our E0 pilot, Chatterbox produced such loops on French (max duration ratio 4.80; `experiments/results/20261107T083326Z_E0_pilot/metrics.json`).
>
> **Module-1** (`pipeline/`) validates the upload (magic bytes, ffprobe, full decode), segments it with an energy-based Cut & Merge, transcribes with Whisper, translates with NLLB-200, synthesises with MMS-TTS and rebuilds the timeline with an `.srt` file.
> **Module-2** (`quality/`) checks every segment with four detectors — D1 round-trip CER from a held-out MMS-CTC model, D2 duration ratio, D3 clipping/silence/empty audio, D4 empty-translation check — and repairs flagged segments with Policy v0. A repair is written as a new file version and kept only if a verification step finds it better; otherwise it is rolled back.
>
> On the dev split (PILOT, dev split, not a result (review/phase1/pilot_metrics.json)) mean round-trip CER was 5.92% (French) and 9.90% (Hindi) over 20 FLEURS clips. The suite has 48 tests, 48 passing, at 86% statement coverage. Phase-1 is a rule-based baseline; the research contribution, A′, is Phase-2 work."

## 2. Code map

| File | Role |
|---|---|
| `pipeline/ingest.py` | `validate_media()`: size ≤ 200 MB, magic bytes, ffprobe duration ≤ 60 min, ffmpeg decode check; `ingest_file()` stores a read-only original (0o444). R1, R9, R11 |
| `pipeline/segmenter.py` | `cut_and_merge_windows()` (windows ≤ 28 s, RMS frames of 20 ms), `segment_and_transcribe()`, `normalize_segment_boundaries()`. R2 |
| `pipeline/reconstruct.py` | `reconstruct_timeline()` with 10 ms fades, `write_srt()`. R4, R8 |
| `quality/detectors.py` | `evaluate_segment()` → `QualityReportData` with D1–D4 flags; NULL when a metric cannot be computed. R5 |
| `quality/policy.py` | `RepairPolicy.decide()`, `verify_candidate()`. R6 |
| `quality/repair.py` | `RepairEngine.run_segment_repair()`: versioned candidates `seg_NNN_vK.wav`, commit or roll back, `RepairActionRecord` log. R6, R11 |
| `ai/registry.py` | Config-driven lazy model cache (`config/models.yaml`). R12 |
| `app/worker.py` | `run_pipeline_job()`, `regenerate_single_segment()`, background `JobWorker`. R9, R10 |
| `app/api/`, `app/templates/` | FastAPI endpoints and the waveform review page. R7 |
| `cli.py` | `run`, `show`, `regenerate` — the same engine as the web app |

## 3. One file end to end

1. `POST /api/projects` (or `cli.py run`) → `ingest_file()` validates, stores the read-only original and a 16000 Hz mono work file; the API answers HTTP 202 and queues the job (R10).
2. `segment_and_transcribe()` cuts and transcribes; `NLLB.translate()` translates each segment; `MMSTTS.synthesize()` writes `seg_NNN_v1.wav` (v1 always uses the fixed seed in `app/worker.py`).
3. `evaluate_segment()` scores each v1 file and stores a row in `quality_reports`. Example of a real repair (`review/phase1/repair_census.json`): segment #4 of job lsl_dev_128104_0001_fr (CER 0.5714 → 0.0, v2 committed).
4. `reconstruct_timeline()` and `write_srt()` assemble the active versions into `storage/exports/<project>/`.

Values for any clip are in `storage/omnicast.db` — read them live with `cli.py show <project_id>`; do not quote remembered numbers.

## 4. Likely questions

1. **Why a cascade and not end-to-end speech-to-speech?** Intermediate text (`src_text`, `tgt_text`) can be inspected and edited (R7), and a defect can be repaired in one stage (`REGENERATE_TTS` vs `RETRANSLATE`).
2. **How do you avoid self-grading in D1?** The in-loop ASR is Whisper; D1 uses `facebook/mms-1b-all`, a wav2vec2 CTC model from a different family (`CLAUDE.md` §6).
3. **Hindi CER normalisation?** `orchestration/quality/text_metrics.py` applies NFKC and casefolding, strips punctuation and symbols, and keeps combining marks (Mc/Mn) so Devanagari vowel signs survive (T28).
4. **What did E0 show?** Chatterbox (n = 8 sentences per language) ran at mean RTF 3.81 (hi) / 3.07 (fr) and looped on French: max duration ratio 4.80, max Whisper round-trip CER 134.3%, max held-out-evaluator CER 24.6% (`experiments/results/20261107T083326Z_E0_pilot/metrics.json`). E0 Whisper WER mean 5.08%, NLLB corpus chrF 59.59 (hi) / 72.96 (fr), main-process peak RSS 5.26 GB.
5. **Is MMS-TTS more intelligible than Chatterbox?** No such claim. When both engines were scored on the same 8 FLEURS dev clips by the same MMS-CTC evaluator (pilot on the dev split, not a final result; experiments/results/20261107T123621Z_cer_like_for_like/metrics.json), the mean round-trip CER was 0.0717 for Chatterbox against 0.0626 for MMS-TTS in French, and 0.0818 against 0.103 in Hindi. So we do not claim MMS-TTS is more intelligible; we switched because it is much faster and did not get stuck in repetition loops.
6. **Why two Python environments?** Chatterbox's dependencies conflict with the main environment, so it runs in `.tools/envs/chatterbox` behind a subprocess worker (`ai/tts/chatterbox_client.py`).
7. **Memory?** Peak RSS of the dev-batch process was 7982.2 MB (`review/phase1/pilot_metrics.json`); with Chatterbox, `unload_inloop_asr_before_tts` in `config/models.yaml` frees Whisper before synthesis.
8. **A `.txt` renamed to `.wav`?** Rejected by the magic-byte check before ffprobe: `INVALID_SIGNATURE`, HTTP 415 (T04, T20).
9. **Originals never overwritten?** `ingest_file()` copies to `storage/originals/`, sets 0o444 and refuses an existing destination (T09).
10. **A worse repair?** `verify_candidate()` requires fewer flags and no CER regression; otherwise the active version stays, both files stay on disk and `accepted = 0` is logged (T17).
11. **Why max_attempts = 2?** It bounds compute on hard segments and escalates persistent defects to `HUMAN_REVIEW` (`config/quality.yaml`, T15).
12. **Bug 2?** After `PATCH`, `regenerate_single_segment()` compared the new text with the already-updated row, treated it as unedited and rolled back; an explicit `new_tgt_text` now marks the edit (T21; `review/phase1/bugs.md`).
13. **Bug 1?** `_git_tree()` in `experiments/runlog.py` staged files in the live git index; it now uses a temporary `GIT_INDEX_FILE` (T26, T27).
14. **Responsive API during long jobs?** Upload returns HTTP 202 after validation; the job runs in the `JobWorker` thread over SQLite in WAL mode (T19). Upload latency was not measured.
15. **Valid `.srt`?** `write_srt()` writes monotonic, non-overlapping SubRip blocks (T12).
16. **Why is `bt_chrf` NULL?** No production caller computes a back-translation, so D4 is only an empty-translation check; undefined metrics are stored as NULL, never imputed (T14, T30).
17. **Thresholds?** D1 CER ≤ 0.35, D2 duration ratio in [0.45, 2.20] (`config/quality.yaml`).
18. **Policy v0 vs A′?** v0 is a fixed rule table that already picks between several actions; A′ (Phase-2) adds stage attribution (labels from oracle stage substitution) and a compute budget. Oracle substitution itself is published (Gu (2026)), so the claim is the application to translated speech, not the method. There is no re-ASR action yet, so either one is added in WP1 or the claim is limited to MT and TTS defects.
19. **What improvement did you make?** The improvement we made was to how this report itself is produced. Before: an independent audit of our first draft (audit/20261107-1544/findings.csv) raised 3 critical findings, and all of them came from text we had typed by hand — a bug figure drawn from retyped log text, test results that no run had produced, and wrongly attributed citations. After: the report and slides are generated by scripts/build_review_docs.py, which reads each figure from an evidence file, and a guard (scripts/review_facts.py) looks each number up again in its source and checks timestamps against git; the build stops if a check fails. The last build checked 288 numbers against 191 trace rows (review/phase1/guard_result.json), and a test copy with one made-up number was rejected (review/phase1/guard_proof.log). The guard has known gaps: a later re-audit found it does not read numbers written as key=value or with a leading minus sign, or text in page headers and grouped shapes. Closing those gaps is on the pending list (Table 8). **And caching?** Measured, not claimed: We also tried caching loaded models between jobs (ModelRegistry in ai/registry.py) and measured it with scripts/bench_improvement.py on one dev clip, three runs per setting (experiments/runs/20261107T150825Z_improvement/metrics.json). The second job took a median of 14.766 s without the cache (range 14.359–14.844) and 13.552 s with it (range 12.794–14.748), a 8.2% reduction. That is below the 10% bar we set beforehand and the ranges overlap, so we do not count caching as an improvement. An earlier 11.32x figure compared a very first run (with one-time download and loading costs) against a warm run, so we withdrew it (ERRATA.md).
20. **Reproduce now?** `scripts/run_evidence.sh` (suite → testcases → completion → report/slides + guard); CLI `PYTHONPATH=. .venv/bin/python cli.py run datasets/derived/phase1_dev_wavs/fleurs_en_val_1548.wav --tgt hi`; web app `.venv/bin/uvicorn app.main:app`.

## 5. Things an examiner may ask about the audit

- **What did the audit find?** An independent integrity audit (`audit/20261107-1544/AUDIT_REPORT.md`, findings in `audit/20261107-1544/findings.csv`) gave a FAIL verdict with 3 S0 and 8 S1 findings: a bug figure rendered from typed text (F-01), test "actual" values not produced by any run (F-02), misattributed citations (F-03), an inflated "peer-reviewed" paper count (F-04), a "closes the gap" claim contradicted by our own gap analysis (F-05), gate G-1 marked met when it was not (F-06), a CER comparison across different evaluators (F-07), a false "0 reads of test splits" statement (F-08), a week-by-week timeline with no supporting dates (F-09), overstated repair claims (F-10), and a D4 "translation adequacy" label for an empty-output check (F-11).
- **What was corrected?** Each finding has one fix commit and one row in `ERRATA.md` (rows F-01 to F-11, plus F-16 for completion %). Corrections are additive: the original claims stay in git history. Structurally, the report, slides and these notes are now generated from script-produced files and a guard re-checks the numbers it can extract (`scripts/review_facts.py`) — a later re-audit (`audit/20261109-1343/guard_check.md`) found formats it misses (key=value, leading minus, headers, grouped shapes), which are on the Phase-2 clean-up list; bug figures can only be rendered from captured logs (`scripts/render_bug_screenshots.py`); test transcripts load only in `experiments/run_final.py`.
- **Why do the git dates not match the work periods?** I worked on the stages from September to early November, but committed the code to this repository in one go afterwards, so every commit from Phase-0 (2026-11-07 13:53) to the first review pack (2026-11-07 15:18) has the same day. The report gives my work periods and labels the git times as tag times. Be ready to show earlier notes, files or emails if the guide asks.
- **Why is G-1 NOT MET?** We had set a feasibility gate for voice cloning (G-1) in research/PHASE0_VERDICT.md §9: "At least one speaker-conditioned TTS covering ≥2 of {hi, fr, de, es} runs locally, with measured RTF making the E4 budget fit in ≤ ~72 h total compute". It is not met. The only speaker-conditioned TTS we piloted (Chatterbox) produced repetition loops, and we never made the E4 compute-budget estimate. MMS-TTS, our Phase-1 default, does not clone the speaker's voice, so voice cloning moves to Phase-2. (`ERRATA.md` row F-06).
- **Why 0 natural repairs on FLEURS?** Across the 40 FLEURS dev-batch jobs (48 segments) the detectors flagged 0 segments on the v1 audio, so the repair loop had nothing to do; the automatic repair count is 0 (`review/phase1/repair_census.json`, `ERRATA.md` row F-10). MMS-TTS on short read sentences rarely fails these thresholds. This is a finding, not a bug: it limits the headroom for selective repair (gate G-2). Next to that natural result, a pre-declared demo exercised the loop on purpose — Because the natural dev audio produced almost no defects, we also ran a controlled perturbation test, planned in RESEARCH_LOG.md before it was run (experiments/runs/20261107T151742Z_perturbation/metrics.json). These are injected defects, not natural ones: 4 of 12 segments in 10 dev jobs were perturbed; detection recall truncate-50% 1.0 (n=2), +12 dB clipping 1.0 (n=1), silence 1.0 (n=1); repairs attempted 4, accepted 4, rolled back 0, escalated to HUMAN_REVIEW 0; false flags on the 8 unperturbed segments: 0. With so few segments this only shows that the loop works end to end; it is not a recall estimate. The clipped segment only just crossed the D3 threshold (clipping fraction 0.0225 against a limit of 0.01), and the rollback and escalation paths were not exercised here (tests T15 and T17 cover them).

- **What did the second audit find?** A re-audit (`audit/20261109-1343/AUDIT_REPORT.md`) confirmed all earlier S0/S1 fixes and raised new items: the guard gaps above; R7 named WaveSurfer.js and R12 implied every model provider was switchable (both restated as built, the R7 and R12 rows of `review/phase1/deviations.md`); model loading contacts huggingface.co unless `HF_HUB_OFFLINE` is set; model revisions are not pinned; NLLB, MMS-TTS and MMS-1B-all are CC-BY-NC-4.0 (academic, non-commercial use); and some repair-verification mutations survive the tests.

## 6. Limitations

1. Mono input normalised to 16000 Hz; no diarisation or music/voice separation.
2. Policy v0 tries `REGENERATE_TTS` first even when the fault is in ASR or MT; stage attribution is Phase-2 work.
3. Speaking-rate changes during repair cannot absorb very long translations; there is no time-stretching.
4. Chatterbox loops on some French sentences (E0); MMS-TTS is the default and is not speaker-conditioned (G-1 NOT MET).
5. D4 is only an empty-translation check; no translation-quality measure exists in Phase-1.
6. Natural defects on the FLEURS dev batch were too rare to exercise repair; see §5.

## 7. Demo script

1. CLI: `PYTHONPATH=. .venv/bin/python cli.py run datasets/derived/phase1_dev_wavs/fleurs_en_val_1548.wav --tgt hi --project-id demo_live_hi` — show the JSON it prints.
2. Web app: `.venv/bin/uvicorn app.main:app`, open the address it prints, upload a `.txt` renamed to `.wav` → HTTP 415 `INVALID_SIGNATURE`.
3. Open `lsl_dev_128104_0001_fr` (64.90 s source, 9 segments; `review/phase1/pilot_metrics.json`) and show the repair trail: segment #4 of job lsl_dev_128104_0001_fr (CER 0.5714 → 0.0, v2 committed).
4. Backup: screenshots in `review/phase1/screenshots/`, bug logs in `review/phase1/bug_evidence/`, and `storage/omnicast.db`.

## 8. Quick-reference numbers (all from evidence files)

| Metric | Value | Source |
|---|---|---|
| Literature matrix | 123 papers (94 peer-reviewed, 24 preprints, 5 of unknown status; research/literature_counts.json) | `research/literature_counts.json` |
| Dev batch, FLEURS validation (20 clips × hi/fr) | ASR WER 4.45%; chrF 56.29 (hi) / 65.94 (fr); round-trip CER 9.90% (hi) / 5.92% (fr); mean job wall 5.52 s (hi) / 6.98 s (fr) | `review/phase1/pilot_metrics.json` |
| LibriSpeech-Long dev-clean (64.90 s clip) | mean segment CER 12.15% (hi) / 7.59% (fr) | `review/phase1/pilot_metrics.json` |
| Repairs | 0 automatic on 40 FLEURS jobs; 1 on LibriSpeech-Long | `review/phase1/repair_census.json` |
| Tests | 48 run, 48 passed, 0 failed; coverage 86% | `review/phase1/junit.xml`, `review/phase1/test_report.txt` |
| Completion (pre-declared weights, `review/phase1/completion_weights.md`) | C1 0.0%, C2 0.0%, C3 70.0%, branch 70.0% | `review/phase1/completion.json` |

## 9. Presenting

Team project: [TO FILL: who presents which slides and who runs the demo]. All repository commits are by Kartik Raghuvanshi.
