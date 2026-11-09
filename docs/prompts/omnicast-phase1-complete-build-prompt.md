# OMNICAST — Complete Phase-1 Build (REVA Phase-1 Review)

> **Paste this into Claude Code in your OMNICAST repo on your laptop.**
> It **replaces** `omnicast-phase0b-closeout-and-phase1-build.md` and `omnicast-phase1-build-prompt.md`.
>

---

## 0. Owner parameters

| Field | Value |
|---|---|
| Student name | |
| SRN | |
| Programme, semester, section | |
| Faculty guide | |
| Review date | |
| Email |  |
| GitHub repository | `[URL]`, or `create private`, or `none` |
| Semester Week 1 start date (used to convert dates to week numbers) | |
| Project title | OMNICAST: An End-to-End AI Studio for Long-Form Audio Production and Multilingual Distribution |
| Module-1 | Media pipeline: ingest → ASR → segmentation → translation → TTS → reconstruction → export |
| Module-2 | Quality assurance: per-segment defect detection → repair policy → verified selective repair with audit log |

**Owner approval:** `APPROVED PHASE 1-BUILD`. My college Phase-1 review is in about 7 days, so I approve this phase ahead of R1/R2. It doubles as the R2 headless pipeline: every stage must also run from the CLI.

Read `CLAUDE.md`, `STATUS.md`, `research/PHASE0_VERDICT.md`, `RESEARCH_LOG.md` and both templates in `review/templates/` before doing anything. Then run `git status` and list `experiments/`, `logs/` and `data/raw/fleurs/`. Do not assume anything from the last session succeeded.

---

## 1. What "complete" means

The review is graded against the two templates. Every section of the report and every slide must be filled with **real** evidence produced by this phase. The table below is the contract: Phase-1 is done when every row has its file.

| Report § | Slide | What it needs | Source / produced in | File(s) |
|---|---|---|---|---|
| 1.1 Problem statement | 2 | Problem, users, why it matters, one measurable success outcome | Phase 0 docs + Part G | `report_content/1_1_problem.md` |
| 1.2 Literature survey | 3 | 4 papers: author, year, venue, approach, strength, limitation | `literature_review.csv` (verified rows only) | `report_content/1_2_literature.md` |
| 1.3 Literature gaps | 2 | 2–3 gaps + the gap my module addresses | `research_gap.md`, `PHASE0_VERDICT.md` | `report_content/1_3_gaps.md` |
| 1.4 Requirements | 4 | R1–R12 with type and priority | §4 of this prompt | `design/requirements.md` |
| 2.1 System design + App. A | 5 | Architecture diagram + 5–6 lines | Part B | `design/as_built/architecture.{svg,png}` |
| 2.2 Detailed design | 6 | Flowchart, UML (class + sequence + use case), DFD level 0 and level 1 | Part B | `design/as_built/*.{svg,png}` |
| 2.3 Design decisions | 5 | 2–3 choices + rejected alternatives | Part B | `design/design_decisions.md` |
| 2.4 Traceability | 6 | R-ID → design element → code → test | Part B, updated at C3 | `design/traceability.csv` |
| 3.1 Checkpoints | 7 | C1 ≈ 30%, C2 ≈ 55%, C3 ≈ 70%, honest actuals | Part D | `review/phase1/checkpoints.md` |
| 3.2 Key features | 8 | What, how, main file/function | Part G | `report_content/3_2_features.md` |
| 3.3 Code quality + optimisation | 8 | Structure, naming, error handling, one measured before/after | Part F | `review/phase1/improvement.md` |
| 3.4 Deviations | — | Changes from the design, with a reason for each | Part B v1 vs as-built | `review/phase1/deviations.md` |
| Evidence screenshots | 8, 10 | Core output (C1), refined output (C2), integrated app (C3), bug before/after | Part D, Part F | `review/phase1/screenshots/` |
| 4.1–4.2 Testing | 9 | T1 normal, T2 boundary, T3 negative; totals; coverage | Part E | `testcases.csv`, `junit.xml`, `coverage.txt` |
| 4.3 Bugs | 10 | Bug, one-line root cause, fix, evidence | Part F | `review/phase1/bugs.md` |
| 4.4 Integration | 10 | How Module-1 and Module-2 connect, integration bugs, fixes | Part F | `review/phase1/integration.md` |
| 5.1 Contribution | 11 | What I designed, coded and tested, with dates/weeks (solo project) | git log | `report_content/5_1_contribution.md` |
| 5.2 Phase-2 plan | 11 | The remaining ~30%: priority, approach, target week | Part G | `report_content/5_2_phase2_plan.md` |
| 5.3 Learnings | 12 | Hardest problem, what I tried, what worked, what I'd change | `bugs.md`, `RESEARCH_LOG.md` | `report_content/5_3_learnings.md` |
| 5.4 Viva | 12 | Answers I can give without notes | Part H | `review/phase1/viva_prep.md` |
| Final files | all | The filled report and deck | Part G | `review/phase1/OMNICAST_Phase1_Report.docx`, `OMNICAST_Phase1_Presentation.pptx` |

**Not producible by you (owner only):** the Week-2 quiz result, signatures, and anything personal left blank in §0. List these in the final hand-off.

---

## 2. Rules for this phase

- **Test splits are off limits.** Do not touch FLEURS `test` or LibriSpeech-Long `test-*`. Downloading the remaining test shard is allowed; reading or evaluating on it is not.
- **No research experiments** beyond the E0 model pilot in Part A.
- **Reuse the Phase 0b model layer; don't duplicate it.** That layer is `base.py`/`ComponentResult`, `WhisperMLX`, `MMSCTC`, `NLLB`, `ChatterboxTTS`, `text_metrics.py` and `runlog.py`.
- **Honesty (CLAUDE.md §5) applies to the report and slides too:**
  - Nothing mocked in production paths.
  - A feature is `PASS` only when its test has run and the output is recorded.
  - Never invent bugs, results, screenshots, timings or completion percentages.
  - Every number in the report and slides must trace to a file in `review/phase1/` or a `[VERIFIED]` source.
- **Dates are real.** The template names Weeks 8, 10 and 14. This build happens in about 7 days.
  - Record each checkpoint's **actual date**, and convert it to a semester week using the Week 1 start date.
  - Never backdate a checkpoint, a screenshot or a design document.
  - If a template label (such as "Week 8") doesn't match the real week, keep the template's label and add the real date next to it.
- **The novelty claim must be honest.** Phase-1 implements a **rule-based v0** of the quality/repair loop. Direction A′ (budget-constrained, stage-attribution-driven action selection, validated by oracle stage substitution) is the Phase-2 research contribution. The report must not claim that Phase-1 delivers A′.

---

## Part A — Close out Phase 0b (Day 1 morning; commit after each step)

| # | Task | Done when |
|---|---|---|
| A1 | **Baseline commit.** Make sure `.gitignore` covers `data/`, `.tools/`, audio files, model caches and `.incomplete` files. Then make two commits: Phase 0 docs, then Phase 0b code. | `git status` is clean apart from ignored files |
| A2 | **Fix `_git_tree`.** It runs `git add -A` on the live index; use a temporary `GIT_INDEX_FILE` instead. Add a test. **Log this in `bugs.md` as a real bug.** | Test passes; staging area unchanged after `new_run()` |
| A3 | **Finish FLEURS.** Resume `fleurs.py` for `es_419 --splits test` and verify SHA-256. Then run `build_fleurs` → `fleurs.csv` and `fleurs_parallel.csv` (with a `data_class` column). | 10/10 shards verified; manifests exist; fixture-path guard test passes |
| A4 | **Smoke test, uninterrupted.** Run `smoke.py` in the foreground: `WhisperMLX → NLLB → ChatterboxTTS → MMSCTC`. Record wall-clock time per stage, peak RSS, and the actual number of TTS steps. | `tts_hi.wav` exists with duration > 0; round-trip CER logged in a run directory |
| A5 | **E0 pilot (gate G-1).** Run on FLEURS **validation** only, `hi` and `fr`. Add `de`/`es` only if `hi`+`fr` finish within 1 hour. Record RTF, peak RSS, ASR WER and TTS round-trip CER, labelled `PILOT — dev split, not a result`. | `metrics.json` exists. You recommend G-1 pass/fail in `STATUS.md`; **I decide** |
| A6 | **Defer literature streams 7–8.** Log their exact scope in `STATUS.md` as deferred until after the review. | Logged |

**TTS speed rule.** Look at the A4/A5 numbers. If Chatterbox makes the Day-6 integration run (20 FLEURS clips + 1 long-form file, including repairs) longer than **3 hours of wall-clock time**:
- add MMS-TTS (`facebook/mms-tts-hin`, `mms-tts-fra`) as a second `TTSModel` implementation;
- make it the default for the app and the 20-clip run;
- keep Chatterbox for one demo clip and the research path;
- record the switch in `deviations.md`.

**Memory.** The machine has 18 GB of unified memory. If having all models loaded at once pushes RSS near that limit, the registry must load models lazily and unload the in-loop ASR before TTS runs. Measure it first.

---

## Part B — Design pack (Day 1 afternoon to Day 2; refreshed at C3)

The templates expect the design to exist before the implementation. Write it now as **`design/v1/`**, dated today. At C3, generate **`design/as_built/`** from the real code. **Never rewrite v1.** Every difference between v1 and as-built goes in `deviations.md`. This keeps §3.4 honest.

**Diagrams.** Write the Mermaid source (`.mmd`) and render each diagram to SVG and to PNG at 2× scale. Use `@mermaid-js/mermaid-cli`; state its licence and pin the version before installing. If a diagram type doesn't render cleanly in Mermaid, PlantUML is fine.

| Diagram | Must show | Maps to |
|---|---|---|
| `architecture` | Browser UI ↔ FastAPI ↔ worker/queue ↔ pipeline (Module-1) ↔ quality (Module-2) ↔ model registry ↔ SQLite + file store (originals read-only, versioned segment audio) ↔ CLI on the same code path | §2.1, slide 5, Appendix A |
| `flowchart` | The main job logic, including the repair decision loop: detect → flags? → policy → action → re-run stage → verify → accept/rollback → attempts < 2? → HUMAN_REVIEW | §2.2, slide 6 |
| `uml_class` | Project, Segment, QualityReport, RepairAction; the ASRModel / Translator / TTSModel interfaces and their implementations; RepairEngine, Policy, Registry | §2.2 |
| `uml_sequence` | Upload → 202 → worker → each stage → detectors → repair → status poll → export | §2.2 |
| `uml_usecase` | Actor: creator/reviewer. Use cases: upload, monitor job, review segments, edit text, regenerate, export | §2.2 |
| `dfd_level0` | Context diagram: user ↔ OMNICAST system ↔ local model store | §2.2 |
| `dfd_level1` | Processes 1.0 Ingest … 7.0 Export, with data stores D1 originals, D2 segments DB, D3 segment audio, D4 repair log | §2.2 |

**Readability rules** (slides are viewed from the back of a room):
- No more than about 12 nodes per diagram. Split a diagram rather than shrink it.
- Labels must stay legible when the PNG is placed at half the slide width.
- Use the same names as the code: class and function names, not paraphrases.

**Also write:**
- `design/system_design.md` (§2.1): components, data stores, interfaces, why each was chosen.
- `design/detailed_design.md` (§2.2): one sentence per diagram saying what it explains.
- `design/design_decisions.md` (§2.3): at least 3 decisions, each with the chosen option, the rejected alternative, and the reason, tagged with evidence. Candidates:
  - local models vs cloud APIs (R11, privacy);
  - FastAPI + SQLite + in-process worker vs Celery/Postgres (single laptop, a 7-day scope);
  - a held-out ASR family (MMS-CTC) as the D1 checker vs the in-loop Whisper (avoids self-grading, CLAUDE.md §6);
  - rule-based policy v0 now vs a learned or budgeted policy (A′, Phase-2);
  - versioned segment audio vs overwriting.
- `design/traceability.csv`: `req_id, requirement, design_element, diagram, code_file:function, test_ids`. At C3, every R-ID must have at least one test ID.

---

## Part C — Build

### C.1 Requirements (the IDs are fixed and appear in the report, the slides and the tests)

| ID | Requirement | Type | Priority |
|---|---|---|---|
| R1 | Upload WAV/MP3/FLAC/M4A. Validate format (ffprobe + file signature), size ≤ 200 MB and duration ≤ 60 min. Reject bad files with a reason | Functional | High |
| R2 | Transcribe English speech into timestamped segments | Functional | High |
| R3 | Translate each segment into the target language (`hi`, `fr`) | Functional | High |
| R4 | Synthesize each segment and reconstruct the full-length audio | Functional | High |
| R5 | Per-segment checks (round-trip CER, duration ratio, clipping/silence) that set defect flags | Functional | High |
| R6 | Selective repair (REGENERATE_TTS / RETRANSLATE / HUMAN_REVIEW): verify each fix, roll back if worse, log every decision | Functional | High |
| R7 | Web review page: play source and generated segments, see flags, edit text, trigger regenerate | Functional | Medium |
| R8 | Export WAV + SRT | Functional | Medium |
| R9 | Status reflects the real backend state; failures show a reason; no mock outputs | Non-functional | High |
| R10 | Long jobs run in the background; upload returns 202; the API stays responsive during a job | Non-functional | Medium |
| R11 | Local processing only; originals never overwritten; no external API calls at inference | Non-functional | High |
| R12 | Each model sits behind an interface and is selected in `config/models.yaml` | Non-functional | Medium |

### C.2 Models (Phase 0b stack)

| Stage | Default | Fallback |
|---|---|---|
| In-loop ASR | `WhisperMLX` | `faster-whisper` small, int8, CPU |
| MT | `NLLB` (record the weights licence) | Opus-MT `en-hi`, `en-fr` |
| TTS | `ChatterboxTTS` (subprocess, Python 3.11 env, seeded) | MMS-TTS VITS (see the speed rule in Part A) |
| D1 evaluator ASR | `MMSCTC` (a different model family from the in-loop ASR) | — |

Update `MODEL_CARDS.md` for each model: model ID, revision SHA, code licence, weights licence, and the RTF and peak RSS **measured** in A4/A5.

### C.3 Layout

Add the following around the existing code. If the existing package layout differs, keep it and record the mapping in `deviations.md`.

```
app/        main.py, api/{projects,segments,export}.py, db.py, models.py, worker.py, templates/, static/ (WaveSurfer.js)
pipeline/   ingest.py, segmenter.py, reconstruct.py   (ASR/MT/TTS go through the Phase 0b wrappers)
quality/    detectors.py, policy.py, repair.py
ai/registry.py      config-driven, loads each model once, lazily
cli.py              omnicast run <file> --tgt hi|fr   (same code path as the worker)
config/models.yaml, config/quality.yaml
tests/{unit,integration,api}, tests/fixtures/ (FIXTURE data class only)
```

### C.4 Module-2: detectors, policy and verification

Thresholds go in `config/quality.yaml`. Set them from FLEURS **validation** only, and write down how you chose each one.

| Detector | Measures | Flag |
|---|---|---|
| D1 | Round-trip CER: MMS-CTC transcription of the generated audio vs the translated text, both passed through the existing Indic-safe `normalize()` | CER > τ_cer → `content` |
| D2 | Generated duration / source duration | outside [r_lo, r_hi] → `timing` |
| D3 | Clipping fraction, silence ratio, empty audio | above limits → `acoustic` |
| D4 (optional) | Back-translation chrF against the source text, labelled as a proxy | below τ → `translation` |

If a metric can't be computed, store `NULL`. Never impute a value.

**Policy v0:**
- `content` or `acoustic` flag → REGENERATE_TTS with a new seed.
- `translation` flag → RETRANSLATE, then TTS.
- At most 2 attempts per segment, then HUMAN_REVIEW.

**Verification:** accept a fix only if the number of flags drops and CER is not worse. Otherwise roll back. Every attempt writes a `RepairAction` row with: action, reason, attempt, accepted, and before/after metrics. Segment audio is versioned (`seg_012_v2.wav`) and never overwritten.

### C.5 Data (dev only; already on disk)

- **FLEURS `en_us` validation:** pick 20 clips with a fixed seed and list them in `datasets/manifests/phase1_dev.csv` (`data_class=REAL`).
- **LibriSpeech-Long `dev-clean`:** 1 file for the long-form demo. Never concatenate clips and call the result long-form audio.
- **Unit tests:** use only generated fixtures.

---

## Part D — Checkpoints and their evidence

The day plan is arranged so that the checkpoints line up with the template's targets **if the work passes**. Report the real number either way.

**Completion % = the sum of the weights of the items whose tests PASS.**

| Phase-1 items (total 70) | Weight | Phase-2 items (total 30) | Weight |
|---|---|---|---|
| R1 ingest & validation | 7 | Stage attribution by oracle substitution | 7 |
| R2 ASR + segments | 9 | Uncertainty + budget-constrained policy (A′) | 5 |
| R3 translation | 7 | Real-data experiments vs strong baselines | 6 |
| R4 TTS + reconstruction | 9 | Voice-cloning TTS + diarization | 5 |
| R5 detectors | 9 | Editing/mastering | 3 |
| R6 repair + verify + log | 9 | Security audit + deployment | 4 |
| R7 review UI | 7 | | |
| R8 export | 4 | | |
| R9–R12 non-functional | 4 | | |
| Test suite ≥ 25 cases, passing | 5 | | |

| Checkpoint | Template label | Planned scope | Planned % | Evidence to capture **at that moment** |
|---|---|---|---|---|
| C1 "core" | Week 8, ≈30% | R1–R4 working through the CLI on a real FLEURS clip | 32 | The CLI run log rendered to PNG, the produced files listed with durations, and the `hi` and `fr` WAV files |
| C2 "complete/refine" | Week 10, ≈55% | + R5, R6, R8 (detectors, repair, export) | 54 | Repair-log table, before/after metrics for one repaired segment, the SRT file, a waveform PNG of the reconstruction |
| C3 "consolidation" | Week 14, ≈70% | + R7, R9–R12, the test suite | 70 | Playwright captures of the running app (list below), test totals, coverage |

At each checkpoint:
- tag the commit (`checkpoint-c1`, `checkpoint-c2`, `checkpoint-c3`);
- add a row to `checkpoints.md`: real date, semester week, the features that pass (each with its test ID), and the completion %;
- save the screenshots under `screenshots/c1/`, `c2/` or `c3/`.

**How to render terminal output and logs to PNG:** build a small HTML page from the **real** log text, then capture it with Playwright at 2× scale. Never retype or edit the output.

**C3 app screenshots (2× scale):**
- `01_projects.png`
- `02_upload_validation_error.png`
- `03_job_progress.png`
- `04_review_flags.png`
- `05_repair_log.png`
- `06_export.png`

---

## Part E — Tests (≥ 25 cases, every one mapped to an R-ID)

- **Keep the 7 existing tests passing.** They count towards the total.
- **Unit tests:**
  - `validate_media`: valid WAV, MP3, FLAC and M4A; a 0-byte file; a `.txt` renamed to `.wav`; a truncated MP3; a 201 MB file; a 61-minute silent file; mono/stereo; 8 kHz and 48 kHz
  - segmenter boundaries
  - detectors on known signals (clipping, silence, empty audio)
  - the policy decision table
  - rollback when a fix makes things worse
  - `_git_tree` index isolation
- **Integration test:** one real FLEURS dev clip end to end. Assert real outputs exist, durations are > 0, SRT timestamps are monotonic, and the RepairAction log is consistent.
- **API tests:**
  - 202 on upload
  - 400/415/413 with a reason
  - status transitions
  - export returns real files
  - the regenerate endpoint works
- **Naming:** at least 3 boundary and 3 negative tests, named `test_T07_boundary_…` / `test_T12_negative_…`.
- **Slow tests:** mark tests that load real models `@pytest.mark.slow`.
- **Final command:** `pytest -v --junitxml=review/phase1/junit.xml --cov=pipeline --cov=quality --cov=app`. Save the output to `test_report.txt` and the coverage to `coverage.txt`.
- **`testcases.csv` columns:** `test_id, requirement_id, type, input, expected, actual, result`. The `actual` column is copied from the real run.
- **For the report and slides,** choose T1 (normal), T2 (boundary) and T3 (negative) from the real table, picking the clearest example of each.

---

## Part F — Bugs, integration and improvement

- **`bugs.md`:** every real bug. For each: symptom, how the root cause was found, a one-line root cause, the fix, the commit hash, and before/after evidence (a log rendered to PNG, or an app screenshot).
  - Start with the `_git_tree` bug.
  - Mark one bug as the **"story bug"** for slide 10: the one with the clearest symptom → investigation → fix. Its before/after images go in `screenshots/bug_before.png` and `bug_after.png`.
  - If there are only two bugs, list two. Do not invent any.
- **`integration.md`:**
  - the interface between Module-1 and Module-2 (what `Segment` carries in, and what `QualityReport`/`RepairAction` carry out);
  - how `RepairEngine` calls back into Module-1 stages;
  - the integration bugs you met and how each was fixed.
- **`improvement.md`:** one measured optimisation, for example:
  - registry caching or lazy unload (peak RSS);
  - loading models once instead of once per segment (wall-clock time);
  - batching MT.
  Give the before/after numbers and the exact commands, and make it a one-liner the slides can use.
- **Code quality notes for §3.3:** a short description of the module structure, naming conventions, error handling (how failures surface as reasons, R9), type hints, and linting (`ruff`). Run `ruff` and record the result.

---

## Part G — Report and slides

### G.1 Content files: `review/phase1/report_content/`

Write one markdown file per template section (see the table in §1). Use plain academic English and the lengths the template asks for (for example, 4–5 lines for 1.1). Keep the evidence tags in these files; strip them only in the final docx/pptx.

- **1.1 Problem:** the problem Module-2 solves inside OMNICAST, who it is for (creators and localisation teams dubbing long-form audio), why it matters, and one measurable success outcome (for example, the share of flagged segments fixed by verified repair, measured on dev).
- **1.2 Literature:** choose the **4 most relevant `verified_via` rows** from `literature_review.csv`, closest to Module-2 and peer-reviewed where possible. Candidates from Phase 0: Vox-Evaluator, AuDirector, LACI, WhisperX, ZeST, LongSpeech. Mark preprints as preprints. Use the venue exactly as verified.
- **1.3 Gaps:** 2–3 gaps taken from `research_gap.md` and `PHASE0_VERDICT.md`. State that Phase-1 addresses the gap with a rule-based verified repair loop, and that Phase-2 targets A′.
- **5.1 Contribution:** this is a solo project. List what I designed, coded and tested, with dates and semester weeks taken from `git log`. Team members: "None (individual project)".
- **5.2 Phase-2 plan:** the 6 Phase-2 items from the completion table. For each: priority, approach (taken from `PHASE0_VERDICT.md` and the method draft), and a target semester week. If the semester calendar is unknown, write `[TO FILL: week]`.
- **5.3 Learnings:** the hardest real problem (from `bugs.md` or `RESEARCH_LOG.md`), what I tried, what worked, and what I'd do differently.
- **Appendix A:** all the diagrams. **Appendix B:** the evidence file index.

### G.2 Fill the templates (python-docx / python-pptx)

Write `scripts/build_review_docs.py`. It reads `report_content/`, the evidence files and the parameters, and writes:
- `review/phase1/OMNICAST_Phase1_Report.docx`, filled from `review/templates/Project Report Template.docx`;
- `review/phase1/OMNICAST_Phase1_Presentation.pptx`, filled from `review/templates/Project_Presentation_Template.pptx`.

Re-run the script whenever the evidence changes, so the documents never drift from it.

**Report:**
- Keep the template's styles, headings, tables and the italic evidence lines.
- Fill every table.
- Replace the italic instruction text with the content.
- Add Appendix A (diagrams) and Appendix B (evidence index) after §5.
- Leave the Declaration table's signature cells empty.

**Deck** (16:9, 12 slides; keep the template's design):

| Slide | How to fill it |
|---|---|
| All | Replace the `[Student name] \| [SRN]` footer text |
| 1 | Title, name, SRN, programme, guide, review date |
| 2, 3, 4, 9, 11 | Fill the existing tables and text boxes. Slide 4 shows R1, R2, R5 and R6 (the most important functional requirements) plus R9 or R11 if a row can be added. All 12 R-IDs are in the report |
| 5, 6, 8, 10 | Each image placeholder is a box shape (`Shape N`) followed by a label (`Text N+1`, for example "[Insert system architecture diagram]"). Insert the PNG fitted inside that box, aspect ratio preserved, then delete the placeholder label. Slide 6: flowchart, one UML diagram (choose the clearest of the three; the others go in the report), and DFD level 1. Slide 8: the 3 strongest C3 screenshots. Slide 10: `bug_before.png` / `bug_after.png` |
| 7 | Set "actual: N%" for each checkpoint. The progress bars are shape pairs (7/8, 11/12, 15/16): track then fill. Set each fill's width to actual% × the track width. Fill in "Features working at each checkpoint" |
| 12 | Hardest problem and learnings; email; GitHub link (or `[TO FILL]`) |
| Speaker notes | Rewrite them as my own talking points for each slide. Keep the template's time budget (10–12 min total) |

**Checks the script must pass:**
1. No leftover template placeholders (`[ ]`, `[Student name]`, `[Insert …]`, `[Screenshot …]`) except the `[TO FILL: …]` fields listed in the hand-off.
2. Every number in the docx and pptx also appears in an evidence file. Keep a `number_trace.csv` listing each value and its source file.
3. No text overflows its box. Check bounding boxes, or shorten the text.
4. If LibreOffice is available, render both files to PDF and then to PNG pages. Look at every page and slide, and fix overlaps, clipped text and unreadable diagrams. If LibreOffice isn't available, say so and skip this check.

---

## Part H — Viva pack: `review/phase1/viva_prep.md`

Written so that I can answer without notes. Each answer cites `file:function`.

1. **Why this design and these technologies, and what were the alternatives?** Take this from `design_decisions.md`.
2. **Diagram-to-code mapping:** a table mapping each node in each diagram to its `file:function` or class. Check it against the as-built class diagram.
3. **Key algorithm:** the repair loop in pseudocode, with complexity.
   - Segmentation: O(n) in the number of ASR segments.
   - Repair: O(S × A × (T_tts + T_asr)) for S segments and A ≤ 2 attempts.
   - Include the worst-case model-call count for the 20-clip run, measured from the logs.
4. **The story bug:** the symptom, how the root cause was found, and the fix.
5. **Phase-2:** what is left and why, and how A′ differs from Phase-1's rule-based policy.
6. **15 likely examiner questions with short answers.** Include:
   - Why not one cloud API?
   - Why measure CER with a different ASR model?
   - What if the TTS output is fluent but mistranslated?
   - How do you know a fix is actually better?
   - What does "70%" mean here?
   - Is FLEURS read speech, and what does that limit?
   - Why are the test splits locked?

---

## Day plan (adjust if blocked; record the actual dates)

| Day | Work | Checkpoint |
|---|---|---|
| 1 | Part A; then the Part B v1 design pack | — |
| 2 | Finish the design pack; skeleton, DB models, ingest and validation (R1); registry over the wrappers; segmenter (R2) | — |
| 3 | MT + TTS + reconstruction through the CLI (R3, R4); end to end on a real clip | **C1** |
| 4 | Detectors, policy, repair engine, verification, audit log, export (R5, R6, R8) | **C2** |
| 5 | FastAPI, worker, review UI (R7, R9, R10) | — |
| 6 | Integration run (20 clips + 1 long-form file); full test suite; bug fixes; C3 screenshots; `pilot_metrics.json` (`PILOT, dev split, not a research result`) | **C3** |
| 7 | As-built design + `deviations.md`; Parts G and H; build and visually check the docx and pptx; final `STATUS.md`; commit and tag | Freeze |

If the plan slips, cut scope in this order: D4, then UI polish, then the long-form demo. Never cut tests, evidence or honesty to protect the schedule. A lower real % is better than an unsupported 70%.

## Stop conditions

- **A model fails:** use the fallback, log it in `bugs.md` and `deviations.md`, and continue.
- **Hugging Face terms not accepted yet:** tell me the exact model or dataset.
- **G-1 is a clear fail:** stop and report before building Part C.4 on top of it.
- **GitHub:** never push without my answer in §0. Never push `data/`, `.tools/`, audio files or model weights.
- **End of Day 7:** freeze and send me the final hand-off, then stop. Do not start E1, R1 or Phase-2. The hand-off must include:
  - the completion % with the per-item PASS/FAIL table;
  - test totals;
  - paths to the docx, pptx and PDF renders;
  - the `[TO FILL]` list (name, SRN, quiz result, signatures, semester weeks, anything else that's blank);
  - known weaknesses an examiner might probe.
