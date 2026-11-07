# OMNICAST Research Log

Chronological, append-only. Each entry: date, phase, action, evidence/output location.

## 2026-11-07 — Phase 0 start
- Environment audit: Apple M3 Pro (12 cores), 18 GB unified memory, no CUDA GPU (MPS only), ~526 GB free disk. ffmpeg and Docker NOT installed. Python 3.9.6 (system), uv available, Node v24.13.0.
- Implication: no large-model fine-tuning; inference limited to models that run on CPU/MPS within ~18 GB; experiments must be sized accordingly.
- Literature + dataset + model reconnaissance launched (6 parallel streams). Raw outputs: research/literature_review/raw/.

## 2026-11-07 — Stream 4 (adaptive repair / novelty adversary) complete
- 28 papers, all marked VERIFIED by the stream. Output: research/literature_review/raw/stream4_adaptive_repair.{csv,md}.
- Independent spot-check (lead researcher, WebFetch of arXiv/ISCA abstract pages):
  - Vox-Evaluator (arXiv:2510.20210): CONFIRMED detect-erroneous-segment → mask → regenerate. Iteration count and WER figures (7.56→5.11) are NOT on the abstract page; taken from the stream's full-text read, not re-checked.
  - LACI "Taming Long-form Text-to-Speech" (arXiv:2609.16989, 15 Sep 2026): CONFIRMED error monitoring + rollback; worst-of-N WER 35.2%→3.4% on >1500-word prompts (Qwen3-TTS-0.6B) per abstract.
  - AuDirector (Interspeech 2026): CONFIRMED closed-loop audit-and-regenerate of defective audio in long-form narratives; no translation in abstract.
- Consequence: Direction A as originally stated ("detect defective segments, regenerate selectively, verify") is CONFIRMED OVERLAP. Candidate narrowed contribution under evaluation: budget-constrained, cross-stage action selection (TTS regen vs retranslate vs rechunk/realign vs human deferral) driven by stage attribution + evaluator uncertainty, for long-form multilingual dubbed speech; selection and evaluation evaluators must come from disjoint model families (Yu & Kang 2026 confound).

## 2026-11-07 — Stream 1 (long-form speech generation) complete
- 25 papers, all marked VERIFIED by the stream. Output: research/literature_review/raw/stream1_longform.{csv,md}.
- Independent spot-check: LFSBench = "Comprehensive Benchmarking of Long-Form Speech Generation in Diverse Scenarios" (Pan et al., Findings of ACL 2026, pp. 2365–2400, DOI 10.18653/v1/2026.findings-acl.112). CONFIRMED via ACL Anthology: 1,101 samples, 17 scenarios, 7 automated metrics. Language coverage (stream reports zh+en only) NOT stated on abstract page — not re-checked.
- Direction B (cross-segment consistency) for monolingual TTS: CONFIRMED OVERLAP (MagpieTTS-LF, context-aware memory TTS, LFSBench timbre consistency). Residual: cross-lingual, timing-constrained continuity.
- Direction C: weak evidence both ways in this stream.
- Stream 1 independently converges with Stream 4: defensible claim is the multi-evaluator, multi-action, cost-aware policy, not detect-and-regenerate per se.

## 2026-11-07 — Stream 3 (quality evaluation / QC) complete
- 38 papers, all marked VERIFIED by the stream; "SpeechMOS" dropped (no paper found). Output: research/literature_review/raw/stream3_quality_eval.{csv,md} incl. evaluator-requirements table.
- Independent spot-check: TTSDS2 (arXiv:2506.19441) Table 3 Spearman-with-MOS values re-read from arXiv HTML — CONFIRMED exactly (e.g., UTMOS 0.51/0.47/-0.12/-0.02; NISQA 0.05/0.05/-0.32/-0.29; SQUIM MOS 0.68/0.48/0.62/0.57).
- Design consequences:
  1. MOS predictors are NOT valid as per-segment naturalness scores (esp. non-English, near-human TTS). Do not use them as continuous policy inputs; at most as gross-defect flags. Naturalness claims require human listening tests.
  2. Policy inputs should be thresholded defect detectors: ASR round-trip CER (skips/hallucination), CometKiwi/xCOMET (critical MT errors; detection ok, span localization weak), windowed speaker similarity (voice switches), DNSMOS (noise/artifacts).
  3. Thresholds calibrated per language/voice on dev data only; uncertain cases → HUMAN_REVIEW.
  4. Final evaluation must use an ASR family disjoint from the one used inside the policy, plus human checks.
  5. Candidate secondary contribution: validating segment-level detector reliability for non-English long-form dubbed speech.

## 2026-11-07 — Stream 6 (model audit) complete
- 58 rows, code vs weights licences separated. Output: research/literature_review/raw/model_audit.{csv,md}. Documentation-only; no weights downloaded or run.
- Independent spot-check (HF cards):
  - ai4bharat/indic-conformer-600m-multilingual: MIT CONFIRMED; card recommends successor "Indic-Transcribe" (bodhan-ai namespace, 25 languages) — CONFIRMED. Bodhan licence terms (Indic Open Model License v1.0) NOT re-checked; stream read only the card summary → treat as UNVERIFIED until full text read.
  - maya-research/maya2-native: Apache-2.0, release 1.0 dated 2026-10-25, 11 Indic + English, zero-shot/cross-lingual cloning, NO watermark — CONFIRMED. Card states NVIDIA CUDA 12.8 required and does NOT establish CPU/MPS support → NOT runnable on this machine without unverified ports.
- Hardware-driven consequences: the TTS options that run on Apple Silicon are limited; TTS choice must be settled by a real pilot, not documentation. NC-licensed weights (NLLB, SeamlessM4T v2, MMS, F5-TTS, CometKiwi, xCOMET, XTTS-v2) acceptable for academic research only; flag for any product use.
- Evaluator-independence note: Maya 2 uses ECAPA internally → do not use ECAPA as the speaker-similarity evaluator for Maya 2 outputs.

## 2026-11-07 — Stream 5 (dataset feasibility) complete
- No audio downloaded. Outputs: datasets/registry/dataset_feasibility.csv, datasets/documentation/dataset_feasibility_report.md.
- Status: USABLE — FLEURS, MLS, LibriSpeech, LibriSpeech-Long, LibriTTS, LibriTTS-R, AMI(+BUT RTTMs). USABLE_WITH_CONDITIONS — Common Voice (Mozilla Data Collective only; no re-hosting/re-identification), IndicVoices (auto-approved gate), IndicVoices-ST (English side mined/MT → NOT usable as reference translations), mTEDx (CC BY-NC-ND). UNVERIFIED — CoVoST 2 (needs CV v4 audio, not listed on MDC; CC0 vs CC BY-NC 4.0 conflict; script loader unsupported). BLOCKED — VoxConverse (audio not available), IndicVoices-R (licence conflict).
- Brief claims: CV Scripted v27.0 / Spontaneous v5.0 (2026-09) VERIFIED by stream. IndicVoices 23.7K h / 11.2K h transcribed (23 Dec 2025) VERIFIED by stream.
- Independent spot-checks (lead researcher):
  - VoxConverse official page text contains "not available on this website" — CONFIRMED BLOCKED (audio).
  - IndicVoices-R: HF API tag license:cc-by-4.0, gated=auto — CONFIRMED. AIKosh listing (aikosh.indiaai.gov.in/home/datasets/details/indicvoices_r.html) reported as CC BY-ND 4.0 via search result; conflict CONFIRMED. Status remains BLOCKED until written confirmation from AI4Bharat. Not resolved by choosing the permissive licence.
- Leakage note: LibriSpeech / LibriTTS / LibriTTS-R / LibriSpeech-Long share dev/test speakers and chapters → every TTS speaker prompt must carry provenance; prompts must not come from the same chapter as the evaluated text.
- Consequence for experiments: CoVoST 2 unavailable in practice → multilingual S2TT with human references will use FLEURS (n-way parallel, sentence id join).

## 2026-11-07 — Stream 2 (dubbing / S2ST / S2TT) complete
- 41 papers, all marked VERIFIED by the stream. Output: research/literature_review/raw/stream2_dubbing_s2st.{csv,md}.
- Independent spot-checks (ACL Anthology abstract pages):
  - HW-TSC "Pause-Aware Automatic Dubbing using LLM and Voice Cloning" (IWSLT 2024, pp. 12–16): CONFIRMED "rerank multiple results based on LSE-D and CER". Candidate count (4), BLEU 46.37→38.13, and CER-not-worse acceptance rule are from the stream's full-text read — NOT re-checked.
  - "Benchmarking Speech-to-Speech Translation Models" (Koudounas et al., Findings EMNLP 2026): CONFIRMED 46 metrics / 8 dimensions / 10 language pairs / FLEURS+CVSS. The limitations-section statement on long-form drift is NOT on the abstract page — NOT re-checked.

## 2026-11-07 — Phase 0 synthesis
- Merged literature matrix: research/literature_review.csv (119 unique, all VERIFIED; 90 peer-reviewed, 24 preprint, 5 unknown) via scripts/merge_literature.py.
- Deliverables written: research/literature_review.md, research/related_work.md, research/research_gap.md, research/PHASE0_VERDICT.md.
- Decision: original Direction A is NOT novel as stated. Recommended contribution A′ = attribution-driven heterogeneous cross-stage correction under a compute budget, with oracle-substitution ground truth (FLEURS gold transcripts + n-way human translations).
- Verdict: CONDITIONAL GO, gated on G-1 TTS feasibility, G-2 defect census, G-3 novelty re-check, G-4 human-eval availability (thresholds pre-declared in PHASE0_VERDICT.md §9).

## 2026-11-07 — Phase 0b (environment, acquisition, pilot harness)
- ffmpeg 9.0.2 from conda-forge into .tools/ffmpeg (Homebrew absent; sudo not available). Python 3.12 uv env (uv.lock). Chatterbox TTS isolated in .tools/envs/chatterbox (py3.11, torch 2.6.0).
- LibriSpeech-Long v0_1 acquired: GCS MD5 match; 960/960 FLAC decoded; durations match durations.tsv (±0.05 s); 16 kHz; no duplicate audio/text; dev/test speaker-disjoint; test-clean 270 files / 14.822 h. 33 files flagged possible_clipping (peak ≥ 0.999) — informational.
- FLEURS parquet (rev 70bb2e8…) downloading; every completed file matches HF LFS SHA-256. speaker_id NOT released in this distribution → NULL in manifest.
- Code: ai/ wrappers (WhisperMLX, MMS-CTC held-out, NLLB, Chatterbox worker/client), experiments/runlog.py (immutable run dirs, worktree tree hash), script-safe normaliser (keeps Indic matras), 7 unit tests passing, DATA_GOVERNANCE.md.
- XTTS-v2 NOT installed: requires owner acceptance of CPML (non-commercial, covers outputs).

## 2026-11-07 — Supervisor-provided papers
- Received 5 PDFs (4 unique; LongSpeech duplicated). Venues verified: LongSpeech arXiv 2601.13539 (comment "ICASSP 2026"; data not yet released); WhisperX Interspeech 2023 pp. 4489–4493 DOI 10.21437/Interspeech.2023-78; MultiAct ICASSP 2026 (arXiv 2602.06765); ZeST IEEE Access 13:8638–8648 DOI 10.1109/ACCESS.2025.3527012.
- Analysis: research/literature_review/guide_papers_analysis.md. Design changes: WhisperX VAD cut&merge for long-form ASR; IER/5-gram-dup detectors; ZeST Table 3 cited as corpus-level stage-substitution precedent for G2; WhisperX states non-English word alignment unevaluated → strengthens G7.
- Launched stream 7 (G-3 novelty re-check, citation crawl) and stream 8 (long-form ST datasets with human references + long-form ST literature).

## 2026-11-07 — Audit 20261107-1544 remediation start
- Independent audit (frozen in commit f4faef7, `audit/20261107-1544/`) returned FAIL: 3 S0, 8 S1. Owner approved remediation (decisions D1=a with fallback b, D2=a, D3=b). Corrections are logged per finding below and in ERRATA.md.

## 2026-11-07 — F-02 fixed (T22 results untraceable)
- T22 always ran fleurs_en_val_1531, not 1548; the reported CERs 0.036/0.015 had no source. T22 now asserts non-NULL CER in [0, 1] and records observed values (tests/conftest.py `observe`, `--observations`).
- testcases.csv is now generated by scripts/build_testcases.py from review/phase1/junit.xml + review/phase1/test_observations.jsonl; description numbers must occur in the test source. Slide 9 reads the CSV. Untraceable walkthrough numbers in integration.md / viva_prep.md deleted.

## 2026-11-07 — F-01 fixed (bug "before" screenshot was not a capture)
- Owner decision D1(a). Defects re-introduced after the fix on throwaway branches repro/bug-1 (eb59ad9: live-index `git add -A`) and repro/bug-2 (793825f: pre-fix `text_edited` check). Real failures captured: test_git_tree_does_not_modify_staging_area FAILED ('?? unstaged.txt' became 'A  unstaged.txt'); T21 FAILED (`assert 1 >= 2`). After-logs captured on the fixed branch (all PASSED).
- scripts/render_bug_screenshots.py rewritten: input must be an existing log Path; figure footer carries the log SHA-256 and commit. Old typed-text figures bug_before.png/bug_after.png removed. bugs.md regenerated from the logs. Guard tests added (T33–T36).

## 2026-11-07 — F-03 fixed (guide papers misattributed)
- Every paper named in the report/slides re-verified on its primary source this session (doi.org CSL-JSON; arXiv abs/HTML; JMLR page): research/citation_table_verified.csv (13 rows, with verified_via and access_date). guide_papers_analysis.md was used only as a lead; it was right on LongSpeech (Yang et al.), MultiAct (Zhang et al., 8.97 h) and ZeST (Nguyen & Sakti); the report table was wrong.
- Also found: literature_review.csv listed 3 authors for "What is lost in Normalization?"; doi metadata lists 2 (Manohar, Pillai). Corrected with the 4 guide rows.
- Venue confirmations: LongSpeech and MultiAct are in ICASSP 2026 proceedings (DOIs 10.1109/icassp55912.2026.11461821 / .11461538); LACI remains an arXiv preprint.

## 2026-11-07 — F-04 fixed ("123 peer-reviewed papers")
- 119 vs 123 reconciled from git: 9d3e75e committed 119 merged stream rows; 5d91cc1 appended the 4 supervisor-provided rows outside merge_literature.py. Phase-0 documents dated before 5d91cc1 correctly said 119.
- Paper counts in the report/slides now come from research/literature_counts.json (scripts/literature_counts.py); the peer-reviewed count moved after F-03 confirmed LongSpeech in ICASSP 2026 proceedings.

## 2026-11-07 — F-05 fixed ("Phase-1 closes Gaps 1 & 2")
- Report/slides now state: Phase-1 implements a rule-based detect → verify → repair baseline that overlaps Vox-Evaluator, AuDirector and LACI; A′ is Phase-2 work. No Phase-1 novelty claim.
- Phase-2 plan gains WP0 (adversarial novelty re-check, gate G-3) and the baselines the audit found missing from the report plan: uniform best-of-N with ASR verifier, full regeneration, random selection at matched budget, oracle upper bound.

## 2026-11-07 — F-06 fixed (G-1 marked "RESOLVED & VERIFIED")
- Owner decision D2(a): Gate G-1 recorded as NOT MET — cloning. Criterion unchanged and quoted verbatim. Phase-1 continues with non-cloning MMS-TTS; voice cloning is Phase-2 work.

## 2026-11-07 — F-07 fixed (French CER "28.82% → 5.92%")
- Recomputed like-for-like (PILOT, dev split, not a result): MMS-CTC round-trip CER on the same 8 E0 FLEURS validation clips for Chatterbox (E0 audio) and MMS-TTS (Phase-1 v1 audio). Run dir experiments/results/20261107T123621Z_cer_like_for_like/ (config, environment, rows.jsonl, metrics.json). Result: no intelligibility gain for MMS-TTS; the original comparison was an evaluator artefact. Fresh Chatterbox scores equal the E0-stored held-out values.

## 2026-11-07 — F-08 fixed ("0 reads of test splits")
- True statement now used: test audio was decoded once for integrity validation during manifest building, and test transcripts were stored in fleurs.csv; no tuning or evaluation used test data.
- Structural lock: build_manifests.py re-run with test splits checksummed only (FLEURS test parquet read with columns=["id","audio"]; LibriSpeech-Long test FLAC bytes hashed; no decode, no .txt opened). Open manifests lost exactly their test rows (diff = deletions only); test rows now in datasets/manifests/locked/ (ids + checksums). experiments/run_final.py is the only loader of test transcripts and refuses without a committed, hash-matched analysis plan. Tests T37–T41; a planted test row in a scratch copy of the manifests was caught.
- Note: the old manifests with test transcripts remain in git history (commits ≤ f4faef7); history is not rewritten.
- **Disclosed incident (audit 20261107-1544):** the independent auditor printed the first 40 characters of one FLEURS en_us test transcript (row fleurs/en_us/test/00000) while inspecting the manifest schema. No further test content was read, and the text was not used anywhere downstream (no threshold, model, metric or document depends on it).
- This remediation session did not open, print or use any test transcript; the old open manifests were overwritten by the rebuild, not parsed.

## 2026-11-07 — F-09 fixed ("Weeks 1–14" timeline)
- Owner decision D3(b). Report/slides now show real dates read from git at build time; template week labels remain only where the template prints them, annotated "actual: <commit time>". Slide 7 states that implementation was compressed into a single sprint. Owner will inform the guide before the review.

## 2026-11-07 — F-10 fixed ("repair & rollback on 20 FLEURS clips")
- review/phase1/repair_census.json (scripts/repair_census.py over storage/omnicast.db): FLEURS dev batch 40 jobs / 48 segments, 0 v1 flags on D1–D4, 0 automatic repairs; LibriSpeech-Long dev-clean 2 jobs / 18 segments, 1 D1 flag, 1 automatic repair (segment #4 of lsl_dev_128104_0001_fr, CER 0.5714 → 0.0, committed). The 2 FLEURS repair_actions rows are manual (one user edit committed, one manual regeneration rolled back).
- Finding: the natural defect rate under MMS-TTS on this dev batch is near zero, which limits selective-repair headroom (relevant to gate G-2 / RQ-headroom). The optional controlled-perturbation demo was NOT run in this session.

## 2026-11-07 — F-11 fixed (D4 "translation adequacy")
- D4 renamed to "empty-translation check" in the report, slides, UI text, viva notes and detector docstring; the word "adequacy" is dropped. A real back-translation chrF proxy (dev-only threshold, documented derivation) is deferred to Phase-2. No behaviour change.

## 2026-11-07 — Structural guard: no untraceable numbers (audit remediation §3)
- scripts/build_review_docs.py rewritten: every number comes from a script-produced file via scripts/review_facts.py (JSON metrics, junit.xml, coverage, generated CSVs, config/code constants, design/requirements.md, git commit times) and is logged to review/phase1/number_trace.csv (value, source, kind, locator).
- After the build, the guard extracts every number from the docx/pptx (incl. speaker notes), re-reads each source to find it, checks every timestamp against `git log`, and fails on deny-listed phrases (verified, resolved, closes the gap, peer-reviewed, 0 reads, weeks) without an evidence pointer. Guard tests T42–T45 prove it rejects planted violations.
- Claims deleted because no script-produced source exists: completion % (32/54/70, "remaining 30%", WP "~10%"), "-91.2% latency", "RTF ~0.09", "1.4s checkpoint reloads", "<150 ms", "-18 dBFS loudness normalisation" (not implemented in pipeline/reconstruct.py), "10–60 minutes", "100% human review", "6 live UI screenshots", "token-6486". Report Table 2 is now copied from design/requirements.md.
- viva_prep.md: false "-18 dBFS"/peak-limit/crossfade, "<150 ms" and "RTF ≈ 0.09" claims removed; banner added that speaking notes are not trace-checked.
- Rendering to PDF for a visual page check could not be completed: Microsoft Word and Keynote AppleScript exports timed out (likely waiting on macOS permission dialogs).

## 2026-11-07 — Phase-1 finish F1: completion % computed from tests (closes audit F-16)
- Owner decision D4: the weight table cited by the build prompt is not available (not in the repo or any recorded session), so the owner set equal weights: R1–R12 + test-suite item (Phase-1) and WP0–WP4 (Phase-2, always 0). `design/completion_weights.csv` + `.md`.
- `scripts/compute_completion.py` → `review/phase1/completion.json`: an item is PASS only if it has ≥1 mapped test (design/traceability.csv → pytest function via the build_testcases catalog) and all of them pass; the suite item needs ≥25 tests, all passing.
- Checkpoints re-run from their tags in detached worktrees under /tmp with the project .venv; untracked inputs symlinked (datasets/derived and data for dev clips, .tools for ffmpeg). First attempt scored C3 at 5.6% because ffmpeg (in untracked .tools/) was missing in the worktree — an environment failure, fixed by the symlink and re-run; only the re-run is recorded. Logs and junit per tag in `review/phase1/checkpoint_runs/`.
- Result: see completion.json (C1 and C2 had only the 10 Phase-0 tests, so no requirement had a mapped test at those tags). Report §3.1, Table 5 and slide 7 bars are drawn from completion.json; `review_facts.SOURCES` now allow-lists evidence files, including completion.json. Tests T46–T47.

## 2026-11-07 — Phase-1 finish F2: caching optimisation re-measured
- `scripts/bench_improvement.py` → `experiments/runs/20261107T150825Z_improvement/` (config, environment with commit + worktree tree hash, runs.jsonl with the exact command per run, metrics.json). Each run is a fresh process serving two jobs on dev clip fleurs_en_val_1548 → hi with Module-2 on. Caching off means a new ModelRegistry per job; on means one shared registry. Runs were interleaved off/on with seeds 0, 1 and 2, under HF_HUB_OFFLINE=1.
- Result: second-job median 14.766 s (off) vs 13.552 s (on), an 8.2% cut; ranges overlap. This is under the 10% bar, so caching is reported plainly and not claimed. Most of the earlier "53.6 s → 4.7 s" gap was one-off first-run cost (file cache, first-time initialisation), not something the registry saves on each job. The headline improvement on slide 8 / §3.3 is now the MMS-TTS default (existing E0 and pilot_metrics.json numbers; the clip sets differ, which is stated).

## 2026-11-07 — Phase-1 finish F3: viva notes under the guard
- `review/phase1/viva_prep.md` is now generated by `scripts/build_viva_prep.py` (called from build_review_docs.py) using only traced facts. `review_facts.check_documents()` takes `extra_md` and checks every line of the notes (numbers re-found in their sources, timestamps against git, deny-list), the same as the docx/pptx. Markdown heading numbers are exempt like section numbers. Audit finding counts come from a new `csv_count` trace kind, which recounts `audit/20261107-1544/findings.csv` at check time.
- Dropped from the old notes (no script-produced source, or wrong): machine "M4 Pro 24 GB" (actually M3 Pro 18 GB), decoding-step counts, token id, walkthrough byte sizes and timings, RSS totals, and the "no test split touched" answer (replaced by the F-08 statement). Added section "Things an examiner may ask about the audit". Test T48.

## 2026-11-07 — Phase-1 finish F5 PRE-DECLARATION: controlled-perturbation repair demo (committed before any run)
**Label everywhere: controlled perturbation, not natural defects.** It is shown next to the natural-defect result (0 automatic repairs on the 40 FLEURS dev-batch jobs, `review/phase1/repair_census.json`), never instead of it.
- **Script:** `experiments/pilot/perturbation_demo.py` (committed with this entry, unchanged before the run). Production code is not modified. The demo wraps the registry's TTS and, for planned segments only, replaces the freshly synthesised v1 waveform with a perturbed copy before Module-2 evaluates it. Repair candidates (v2, v3) are never perturbed. The demo uses its own storage root `storage/perturbation_demo/<run_id>/`, so `storage/omnicast.db` and the natural census are untouched.
- **Data:** FLEURS en_us **validation** only (`datasets/manifests/phase1_dev.csv`). 5 clips = `random.Random(20261107).sample(sorted(flores_ids), 5)` = 1639, 1594, 1601, 1519, 1536; target languages hi and fr → 10 jobs.
- **Seed:** 20261107.
- **Perturbations (applied to v1 TTS audio):** `truncate_50` keeps the first 50% of samples. `clip_plus12db` applies +12 dB gain (×10^(12/20)) and hard-clips to [-1, 1]. `silence` replaces every sample with 0 (same length).
- **Which segments (seeded 30%):** a pre-pass segments each clip once (Module-1 ASR + Cut & Merge, language-independent). The pool is every (clip, language, segment), k = ceil(0.30 × |pool|), and the segments are `random.Random(20261107).shuffle(pool)[:k]`. Types are assigned round-robin in the order truncate_50, clip_plus12db, silence along that shuffled order. The plan is written to `plan.json` before any job runs. Every perturbed segment is labelled `data_class = PERTURBED` and all others `REAL` (table `segment_labels` in the demo DB).
- **Expected detector → action (Policy v0, `quality/policy.py`):**
  - truncate_50 → D1 content (round-trip CER > 0.35). D2 timing fires only if the halved duration ratio drops below 0.45. Action REGENERATE_TTS.
  - clip_plus12db → D3 acoustic (clipping fraction > 0.01), assuming MMS-TTS peaks are above about 0.25 so that the gain clips; D1 may also fire. Action REGENERATE_TTS.
  - silence → D3 acoustic (silence ratio > 0.85) and D1 content (empty transcript). Action REGENERATE_TTS.
  - Known risk, declared now: `verify_candidate()` rejects a candidate whose CER is higher than v1's. A clean re-synthesis of a clipped-but-intelligible v1 can therefore be rolled back, and after max_attempts = 2 the segment escalates to HUMAN_REVIEW.
- **Success criteria (each reported PASS/FAIL from the DB):**
  - S1 detection recall: every perturbed segment is flagged by at least one detector; recall = 1.0 for each type.
  - S2 expected detector: for each type, every perturbed segment is flagged by all of its expected detectors (truncate: content; clip: acoustic; silence: acoustic + content).
  - S3 no silent acceptance: every perturbed segment gets at least one repair attempt and ends REPAIRED or HUMAN_REVIEW. Accepted, rolled-back and escalated counts are reported as found.
  - S4 specificity: 0 flags and 0 repair attempts on unperturbed (REAL) segments.
  - S5 provenance: perturbations applied = planned k, and no versioned file is overwritten.
- **Reported from the DB:** detection recall per type, repairs attempted/accepted/rolled back, HUMAN_REVIEW escalations, false flags on unperturbed segments → `experiments/runs/<id>_perturbation/{plan.json, segments.csv, metrics.json}`.

## 2026-11-07 — Phase-1 finish F5 RESULT: controlled-perturbation repair demo (controlled perturbation, not natural defects)
- Run `experiments/runs/20261107T151742Z_perturbation/` at commit d8669de (the pre-declaration commit; script unchanged). The demo DB is `storage/perturbation_demo/20261107T151742Z_perturbation/omnicast.db` (gitignored; its sha256 is in metrics.json, and per-segment rows are exported to segments.csv).
- The plan followed the pre-declaration: pool 12 segments (clip 1519 has 2 segments, the others 1, × hi/fr), k = 4 perturbed: truncate_50 ×2, clip_plus12db ×1, silence ×1. The wrapper applied exactly 4 perturbations.
- S1 PASS: recall 1.0 for every type. S2 PASS: truncate → content (one also timing), clip → acoustic, silence → acoustic + content. S3 PASS: 4 repair attempts, 4 accepted, 0 rolled back, 0 HUMAN_REVIEW, all 4 REPAIRED. S4 PASS: 0 flags and 0 repairs on the 8 unperturbed segments. S5 PASS.
- Limits, stated wherever the demo is shown: n = 4 shows the loop working end to end and is not a recall estimate. The clipped segment barely crossed D3 (clipping fraction 0.0225 vs threshold 0.01). The declared rollback/escalation risk did not occur, so those paths were not exercised here (they are covered by unit tests T15/T17). Report §4.4, slide 10 and viva_prep.md show the demo next to the natural result (0 automatic repairs on 40 FLEURS jobs), never instead of it.

## 2026-11-07 — Phase-1 finish F4: PDFs rendered without Word/Keynote
- LibreOffice 26.8.2.2 (MPL-2.0) installed through Homebrew; the default mirror stalled, so the identical DMG (299,236,406 bytes) was fetched from another TDF mirror into Homebrew's cache, and `brew install` verified its SHA-256. Headless export of the docx and pptx; every page rendered to PNG (scripts/render_pdf_pages.swift) and inspected; layout fixes in scripts/build_review_docs.py (see review/phase1/deviations.md); rebuilt and re-checked until clean. No Word lock file was present.

## 2026-11-07 — Phase-1 finish B1: pre-declared completion weights replace the improvised ones
- The owner supplied the weight table pre-declared in the Phase-1 build prompt (Phase-1 70: R1 7, R2 9, R3 7, R4 9, R5 9, R6 9, R7 7, R8 4, R9–R12 1 each, test suite 5; Phase-2 30). It is committed as `review/phase1/completion_weights.md`, which `scripts/compute_completion.py` now parses. The build prompt itself is not in the repo; provenance is the owner's statement.
- HEAD and every checkpoint tag were re-run (`--rerun-checkpoints`). Per-item PASS/FAIL is unchanged; only the weights differ. The equal-weights 72.2% is withdrawn (ERRATA), and `design/completion_weights.md` is marked SUPERSEDED.

## 2026-11-07 — Phase-1 finish B2: "ran at this tag" column (run evidence, no tests yet)
- checkpoints.md and slide 7 have a separate column listing only features with run evidence committed in that tag's commit (`git show <tag> --stat`). C1: c1_hi.log, c1_fr.log and c1_cli_run.png (both CLI projects COMPLETED with WAV + SRT). C2: pilot_metrics.json (validation/dev-clean only), c2_repair_log.png, c2_export.srt and c2_waveform.png. C3: the studio screenshots. The strict test-based % is unchanged (left column, bars from completion.json).

## 2026-11-07 — Phase-1 finish B3: the improvement is the traceability guard
- The "Improvement I made" (slide 8, report §3.3, viva Q19, improvement.md) is now the guard. Before: the three S0 findings (F-01, F-02, F-03) came from hand-typed content. After: the build fails on any untraceable number. N comes from the guard's own output (`check_documents(..., result_path=)` writes `review/phase1/guard_result.json`; only the build passes result_path, so test runs never overwrite it). The build was run until N was stable.
- Proof: `scripts/prove_guard.py` → `review/phase1/guard_proof.log`. On temp copies the clean pack passes and an injected untraceable number fails; the real files are unchanged.
- Caching (F2, 8.2%) stays in improvement.md and the report as "measured, not claimed".

## 2026-11-07 — Phase-1 finish B4: slide 6 UML, Fig 2.1 re-layout, cropped bug logs
- Slide 6 now shows the use-case diagram (the class diagram stays in the report). The architecture diagram was re-laid out (spacing/font only, content unchanged) and only that file was re-rendered. The bug-log figures are cropped to the relevant lines, with the full-log SHA-256 and the line range in the footer (T36 extended). Both PDFs were re-rendered with LibreOffice and every page checked; the proof log was re-run on the final files.
