"""Generate review/phase1/viva_prep.md from the same traced facts as the report (Phase-1 finish F3).

Every number in the notes comes from scripts/review_facts.py helpers (J/T/git) and is re-checked by
review_facts.check_documents(..., extra_md=[viva_prep.md]) together with the docx and pptx. Hand edits to
viva_prep.md are overwritten: change this script instead.
"""
from __future__ import annotations

from pathlib import Path

import review_facts as F
from review_facts import J

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "review/phase1/viva_prep.md"
FINDINGS = "audit/20261107-1544/findings.csv"
E0 = "experiments/results/20261107T083326Z_E0_pilot/metrics.json"
PILOT = "review/phase1/pilot_metrics.json"


def build(f: dict) -> Path:
    s0, s1 = F.count_rows(FINDINGS, "severity", "S0"), F.count_rows(FINDINGS, "severity", "S1")
    e0_wer = J(E0, "asr_wer_whisper.mean", "pct2")
    e0_chrf_hi, e0_chrf_fr = J(E0, "per_lang.hi.mt_corpus_chrf", "r2"), J(E0, "per_lang.fr.mt_corpus_chrf", "r2")
    e0_fr_cer_ho = J(E0, "per_lang.fr.tts_cer_heldout.max", "pct1")
    e0_rss = J(E0, "main_peak_rss_gb", "r2")
    peak_rss = J(PILOT, "peak_rss_mb")
    lsl_cer_hi, lsl_cer_fr = J(PILOT, "librispeech_long_dev_clean.hi.mean_segment_cer", "pct2"), J(PILOT, "librispeech_long_dev_clean.fr.mean_segment_cer", "pct2")
    ju, cov = f["ju"], f["cov"]
    fl = "groups.fleurs_dev_batch"
    census = "review/phase1/repair_census.json"
    fl_segs, fl_flagged = J(census, fl + ".segments"), J(census, fl + ".v1_flagged_segments")

    md = f"""> **Generated file — do not edit by hand.** Written by `scripts/build_viva_prep.py` from the same evidence as the report. Every number below is re-found in its source file at build time by the guard in `scripts/review_facts.py` (trace rows: `review/phase1/number_trace.csv`). Speaking notes only: when in doubt, quote the report or slides.

# Phase-1 viva preparation (`review/phase1/viva_prep.md`)

## 1. Elevator pitch (spoken)

> "OMNICAST is a local AI studio that turns long-form English audio into Hindi and French (and, by configuration, German and Spanish).
>
> A cascaded ASR → MT → TTS pipeline runs open-loop: one bad segment — an ASR error, an over-long translation, a TTS repetition loop — is stitched silently into the output. In our E0 pilot, Chatterbox produced such loops on French (max duration ratio {f['e0_fr_dur_max']}; `{E0}`).
>
> **Module-1** (`pipeline/`) validates the upload (magic bytes, ffprobe, full decode), segments it with an energy-based Cut & Merge, transcribes with Whisper, translates with NLLB-200, synthesises with MMS-TTS and rebuilds the timeline with an `.srt` file.
> **Module-2** (`quality/`) checks every segment with four detectors — D1 round-trip CER from a held-out MMS-CTC model, D2 duration ratio, D3 clipping/silence/empty audio, D4 empty-translation check — and repairs flagged segments with Policy v0. A repair is written as a new file version and kept only if a verification step finds it better; otherwise it is rolled back.
>
> On the dev split ({f['pilot_label']}) mean round-trip CER was {f['cer_fr']}% (French) and {f['cer_hi']}% (Hindi) over {f['n_clips']} FLEURS clips. The suite has {ju['tests']} tests, {ju['passed']} passing, at {cov['cover']}% statement coverage. Phase-1 is a rule-based baseline; the research contribution, A′, is Phase-2 work."

## 2. Code map

| File | Role |
|---|---|
| `pipeline/ingest.py` | `validate_media()`: size ≤ {f['max_mb']} MB, magic bytes, ffprobe duration ≤ {f['max_min']} min, ffmpeg decode check; `ingest_file()` stores a read-only original ({f['mode']}). R1, R9, R11 |
| `pipeline/segmenter.py` | `cut_and_merge_windows()` (windows ≤ {f['win_s']} s, RMS frames of {f['frame_ms']} ms), `segment_and_transcribe()`, `normalize_segment_boundaries()`. R2 |
| `pipeline/reconstruct.py` | `reconstruct_timeline()` with {f['fade_ms']} ms fades, `write_srt()`. R4, R8 |
| `quality/detectors.py` | `evaluate_segment()` → `QualityReportData` with D1–D4 flags; NULL when a metric cannot be computed. R5 |
| `quality/policy.py` | `RepairPolicy.decide()`, `verify_candidate()`. R6 |
| `quality/repair.py` | `RepairEngine.run_segment_repair()`: versioned candidates `seg_NNN_vK.wav`, commit or roll back, `RepairActionRecord` log. R6, R11 |
| `ai/registry.py` | Config-driven lazy model cache (`config/models.yaml`). R12 |
| `app/worker.py` | `run_pipeline_job()`, `regenerate_single_segment()`, background `JobWorker`. R9, R10 |
| `app/api/`, `app/templates/` | FastAPI endpoints and the waveform review page. R7 |
| `cli.py` | `run`, `show`, `regenerate` — the same engine as the web app |

## 3. One file end to end

1. `POST /api/projects` (or `cli.py run`) → `ingest_file()` validates, stores the read-only original and a {f['sr']} Hz mono work file; the API answers HTTP {f['http202']} and queues the job (R10).
2. `segment_and_transcribe()` cuts and transcribes; `NLLB.translate()` translates each segment; `MMSTTS.synthesize()` writes `seg_NNN_v1.wav` (v1 always uses the fixed seed in `app/worker.py`).
3. `evaluate_segment()` scores each v1 file and stores a row in `quality_reports`. Example of a real repair (`{census}`): {f['repair_fact']}.
4. `reconstruct_timeline()` and `write_srt()` assemble the active versions into `storage/exports/<project>/`.

Values for any clip are in `storage/omnicast.db` — read them live with `cli.py show <project_id>`; do not quote remembered numbers.

## 4. Likely questions

1. **Why a cascade and not end-to-end speech-to-speech?** Intermediate text (`src_text`, `tgt_text`) can be inspected and edited (R7), and a defect can be repaired in one stage (`REGENERATE_TTS` vs `RETRANSLATE`).
2. **How do you avoid self-grading in D1?** The in-loop ASR is Whisper; D1 uses `facebook/mms-1b-all`, a wav2vec2 CTC model from a different family (`CLAUDE.md` §6).
3. **Hindi CER normalisation?** `orchestration/quality/text_metrics.py` applies NFKC and casefolding, strips punctuation and symbols, and keeps combining marks (Mc/Mn) so Devanagari vowel signs survive (T28).
4. **What did E0 show?** Chatterbox (n = {f['e0_n']} sentences per language) ran at mean RTF {f['e0_rtf_hi']} (hi) / {f['e0_rtf_fr']} (fr) and looped on French: max duration ratio {f['e0_fr_dur_max']}, max Whisper round-trip CER {f['e0_fr_cer_max']}%, max held-out-evaluator CER {e0_fr_cer_ho}% (`{E0}`). E0 Whisper WER mean {e0_wer}%, NLLB corpus chrF {e0_chrf_hi} (hi) / {e0_chrf_fr} (fr), main-process peak RSS {e0_rss} GB.
5. **Is MMS-TTS more intelligible than Chatterbox?** No such claim. {f['lfl_str']}
6. **Why two Python environments?** Chatterbox's dependencies conflict with the main environment, so it runs in `.tools/envs/chatterbox` behind a subprocess worker (`ai/tts/chatterbox_client.py`).
7. **Memory?** Peak RSS of the dev-batch process was {peak_rss} MB (`{PILOT}`); with Chatterbox, `unload_inloop_asr_before_tts` in `config/models.yaml` frees Whisper before synthesis.
8. **A `.txt` renamed to `.wav`?** Rejected by the magic-byte check before ffprobe: `INVALID_SIGNATURE`, HTTP {f['http415']} (T04, T20).
9. **Originals never overwritten?** `ingest_file()` copies to `storage/originals/`, sets {f['mode']} and refuses an existing destination (T09).
10. **A worse repair?** `verify_candidate()` requires fewer flags and no CER regression; otherwise the active version stays, both files stay on disk and `accepted = 0` is logged (T17).
11. **Why max_attempts = {f['max_att']}?** It bounds compute on hard segments and escalates persistent defects to `HUMAN_REVIEW` (`config/quality.yaml`, T15).
12. **Bug 2?** After `PATCH`, `regenerate_single_segment()` compared the new text with the already-updated row, treated it as unedited and rolled back; an explicit `new_tgt_text` now marks the edit (T21; `review/phase1/bugs.md`).
13. **Bug 1?** `_git_tree()` in `experiments/runlog.py` staged files in the live git index; it now uses a temporary `GIT_INDEX_FILE` (T26, T27).
14. **Responsive API during long jobs?** Upload returns HTTP {f['http202']} after validation; the job runs in the `JobWorker` thread over SQLite in WAL mode (T19). Upload latency was not measured.
15. **Valid `.srt`?** `write_srt()` writes monotonic, non-overlapping SubRip blocks (T12).
16. **Why is `bt_chrf` NULL?** No production caller computes a back-translation, so D4 is only an empty-translation check; undefined metrics are stored as NULL, never imputed (T14, T30).
17. **Thresholds?** D1 CER ≤ {f['cer_max']}, D2 duration ratio in [{f['r_lo']}, {f['r_hi']}] (`config/quality.yaml`).
18. **Policy v0 vs A′?** v0 is a fixed rule table that already picks between several actions; A′ (Phase-2) adds stage attribution (labels from oracle stage substitution) and a compute budget. Oracle substitution itself is published (Gu (2026)), so the claim is the application to translated speech, not the method. There is no re-ASR action yet, so either one is added in WP1 or the claim is limited to MT and TTS defects.
19. **What improvement did you make?** {f['guard_str']} **And caching?** {f['imp_viva']}
20. **Reproduce now?** `scripts/run_evidence.sh` (suite → testcases → completion → report/slides + guard); CLI `PYTHONPATH=. .venv/bin/python cli.py run datasets/derived/phase1_dev_wavs/fleurs_en_val_1548.wav --tgt hi`; web app `.venv/bin/uvicorn app.main:app`.

## 5. Things an examiner may ask about the audit

- **What did the audit find?** An independent integrity audit (`audit/20261107-1544/AUDIT_REPORT.md`, findings in `{FINDINGS}`) gave a FAIL verdict with {s0} S0 and {s1} S1 findings: a bug figure rendered from typed text (F-01), test "actual" values not produced by any run (F-02), misattributed citations (F-03), an inflated "peer-reviewed" paper count (F-04), a "closes the gap" claim contradicted by our own gap analysis (F-05), gate G-1 marked met when it was not (F-06), a CER comparison across different evaluators (F-07), a false "0 reads of test splits" statement (F-08), a week-by-week timeline with no supporting dates (F-09), overstated repair claims (F-10), and a D4 "translation adequacy" label for an empty-output check (F-11).
- **What was corrected?** Each finding has one fix commit and one row in `ERRATA.md` (rows F-01 to F-11, plus F-16 for completion %). Corrections are additive: the original claims stay in git history. Structurally, the report, slides and these notes are now generated from script-produced files and a guard re-checks the numbers it can extract (`scripts/review_facts.py`) — a later re-audit (`audit/20261109-1343/guard_check.md`) found formats it misses (key=value, leading minus, headers, grouped shapes), which are on the Phase-2 clean-up list; bug figures can only be rendered from captured logs (`scripts/render_bug_screenshots.py`); test transcripts load only in `experiments/run_final.py`.
- **Why do the git dates not match the work periods?** I worked on the stages from September to early November, but committed the code to this repository in one go afterwards, so every commit from Phase-0 ({f['t_p0']}) to the first review pack ({f['t_review']}) has the same day. The report gives my work periods and labels the git times as tag times. Be ready to show earlier notes, files or emails if the guide asks.
- **Why is G-1 NOT MET?** {f['g1']} (`ERRATA.md` row F-06).
- **Why 0 natural repairs on FLEURS?** Across the {f['fl_jobs']} FLEURS dev-batch jobs ({fl_segs} segments) the detectors flagged {fl_flagged} segments on the v1 audio, so the repair loop had nothing to do; the automatic repair count is {f['fl_auto']} (`{census}`, `ERRATA.md` row F-10). MMS-TTS on short read sentences rarely fails these thresholds. This is a finding, not a bug: it limits the headroom for selective repair (gate G-2). Next to that natural result, a pre-declared demo exercised the loop on purpose — {f['pert_str']}

- **What did the second audit find?** A re-audit (`audit/20261109-1343/AUDIT_REPORT.md`) confirmed all earlier S0/S1 fixes and raised new items: the guard gaps above; R7 named WaveSurfer.js and R12 implied every model provider was switchable (both restated as built, the R7 and R12 rows of `review/phase1/deviations.md`); model loading contacts huggingface.co unless `HF_HUB_OFFLINE` is set; model revisions are not pinned; NLLB, MMS-TTS and MMS-1B-all are CC-BY-NC-4.0 (academic, non-commercial use); and some repair-verification mutations survive the tests.

## 6. Limitations

1. Mono input normalised to {f['sr']} Hz; no diarisation or music/voice separation.
2. Policy v0 tries `REGENERATE_TTS` first even when the fault is in ASR or MT; stage attribution is Phase-2 work.
3. Speaking-rate changes during repair cannot absorb very long translations; there is no time-stretching.
4. Chatterbox loops on some French sentences (E0); MMS-TTS is the default and is not speaker-conditioned (G-1 NOT MET).
5. D4 is only an empty-translation check; no translation-quality measure exists in Phase-1.
6. Natural defects on the FLEURS dev batch were too rare to exercise repair; see §5.

## 7. Demo script

1. CLI: `PYTHONPATH=. .venv/bin/python cli.py run datasets/derived/phase1_dev_wavs/fleurs_en_val_1548.wav --tgt hi --project-id demo_live_hi` — show the JSON it prints.
2. Web app: `.venv/bin/uvicorn app.main:app`, open the address it prints, upload a `.txt` renamed to `.wav` → HTTP {f['http415']} `INVALID_SIGNATURE`.
3. Open `lsl_dev_128104_0001_fr` ({f['lsl_src']} s source, {f['lsl_nseg']} segments; `{PILOT}`) and show the repair trail: {f['repair_fact']}.
4. Backup: screenshots in `review/phase1/screenshots/`, bug logs in `review/phase1/bug_evidence/`, and `storage/omnicast.db`.

## 8. Quick-reference numbers (all from evidence files)

| Metric | Value | Source |
|---|---|---|
| Literature matrix | {f['lit_str']} | `research/literature_counts.json` |
| Dev batch, FLEURS validation ({f['n_clips']} clips × hi/fr) | ASR WER {f['wer']}%; chrF {f['chrf_hi']} (hi) / {f['chrf_fr']} (fr); round-trip CER {f['cer_hi']}% (hi) / {f['cer_fr']}% (fr); mean job wall {f['wall_hi']} s (hi) / {f['wall_fr']} s (fr) | `{PILOT}` |
| LibriSpeech-Long dev-clean ({f['lsl_src']} s clip) | mean segment CER {lsl_cer_hi}% (hi) / {lsl_cer_fr}% (fr) | `{PILOT}` |
| Repairs | {f['fl_auto']} automatic on {f['fl_jobs']} FLEURS jobs; {f['ls_auto']} on LibriSpeech-Long | `{census}` |
| Tests | {ju['tests']} run, {ju['passed']} passed, {ju['failures']} failed; coverage {cov['cover']}% | `review/phase1/junit.xml`, `review/phase1/test_report.txt` |
| Completion (pre-declared weights, `review/phase1/completion_weights.md`) | C1 {f['pct_c1']}%, C2 {f['pct_c2']}%, C3 {f['pct_c3']}%, branch {f['pct_head']}% | `review/phase1/completion.json` |

## 9. Presenting

Team project: [TO FILL: who presents which slides and who runs the demo]. All repository commits are by Kartik Raghuvanshi.
"""
    OUT.write_text(md, encoding="utf-8")
    print(f"[OK] Saved {OUT.relative_to(ROOT)}")
    return OUT
