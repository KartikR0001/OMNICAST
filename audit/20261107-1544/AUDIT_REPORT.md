# OMNICAST — Independent Integrity & Evidence Audit

Run `20261107-1544` · scope `AUDIT_SCOPE = full` · auditor: fresh Claude Code session (did not do the build work) · repo HEAD `1976a1c` plus 4 uncommitted trailing-newline edits in `review/phase1/`.

## 1. Verdict: **FAIL**

There are three S0 findings. Two numbers presented as test results in the report and slides have no raw source (F-02). A "real failure reproduction" screenshot was rendered from hand-typed HTML whose log text never existed in any commit (F-01). The report's literature table misattributes the supervisor's guide papers, contradicting the project's own PDF-based analysis (F-03).

The engineering core holds up well:
- all 32 tests pass;
- coverage and ruff claims reproduce;
- dataset checksums match the official sources;
- pilot metrics recompute within tolerance;
- the one autonomous repair reproduces exactly;
- the kill test fails loudly;
- no production mock was found.

The failures are in the review documents, not in the pipeline.

## 2. Scope and limits
- **Large parts NOT AUDITED.** Four parallel sub-auditors were terminated by the account's 5-hour API limit (resets 17:20 IST). That left these sections without independent web evidence:
  - §4 citation authenticity;
  - §5 adversarial gap search;
  - §10 licences;
  - the web parts of §6 (VoxConverse / IndicVoices-R pages, dataset licences).

  The data sub-auditor had already saved hashes and official listings, and I completed those comparisons myself.
- Also NOT AUDITED, for time:
  - mutation testing (§8.3);
  - network monitoring and the mid-job worker kill (§7.2.4–5);
  - per-tag worktree test runs (§11.4);
  - screenshot re-capture (§11.5);
  - pyreverse diagram comparison (§11.9);
  - evidence-tag scan (§12);
  - secrets scan and upload hardening (§13).
- Sampling frame for §4: `work/lit_sampling_frame.csv` (36 scope rows, 87-row frame, 30 sampled with `random.Random(20261107)`). It was built but not checked.
- **Auditor deviation (disclosed):** I printed the first 40 characters of one FLEURS en_us test transcript while inspecting the manifest schema. No other test content was read, decoded or used.

## 3. S0 and S1 findings (full evidence in `findings.csv`)

| ID | Sev | Claim → evidence → impact → fix |
|---|---|---|
| F-01 | S0 | "Real Failure Reproduction Before Fix" (Fig 4.1). `scripts/render_bug_screenshots.py:57-77` hard-codes the text. Bug 2's quoted audit-log string occurs in no commit (`git log -S`). Pre-fix code for both bugs is absent from history. → The screenshot cannot be traced. → Reproduce the bugs for real, or re-caption. |
| F-02 | S0 | T22 "actual" values (clip 1548, hi CER 0.036, fr CER 0.015) in report Table 6, slide 9 and testcases.csv. T22 runs clip **1531** (`test_e2e_fleurs_dev.py:15`, unchanged since checkpoint-c3). DB CERs are 0.0435/0.0 (1548) and 0.0541/0.0686 (1531). "0.036"/"0.015" appear only in the docs. |
| F-03 | S0 | Report Table 1 / slide 3 gives "Elizalde et al." (ZeST), "Yasuda et al., 585.9 h" (MultiAct), "Lv et al., 506 h" (LongSpeech) and "lim et al." (normalisation). These contradict `guide_papers_analysis.md:7-10,44` (Nguyen & Sakti; Zhang et al., 8.97 h; Yang et al., ~100k × 10 min) and CSV row 87 (Manohar et al.). NLLB and MMS are not in the verified CSV. |
| F-04 | S1 | "123 peer-reviewed papers": the CSV says 93 yes / 25 preprint / 5 unknown. Guide rows carry placeholder authors and venue yet are marked VERIFIED. |
| F-05 | S1 | "Phase-1 closes Gaps 1 & 2" contradicts research_gap.md:16-22, where Phase-0 itself found closed-loop verify/regenerate prior art. |
| F-06 | S1 | G-1 is marked "RESOLVED & VERIFIED", but its pre-declared criterion (speaker-conditioned TTS, E4 budget ≤72 h) is not met: MMS-TTS is not speaker-conditioned and there is no budget computation. E0 n=8 vs a planned ~50. |
| F-07 | S1 | "fr CER 28.82 %→5.92 % (−79.5 %)" compares a Whisper round-trip (E0, n=8) with MMS-CTC (pilot, n=20). E0's own MMS-CTC CER was 7.17 %. |
| F-08 | S1 | Slide 10 "0 reads of test splits": test audio is fully decoded in `build_manifests.py`, and 3,511 test transcripts sit in the committed `fleurs.csv`. No tuning or evaluation on test was found. |
| F-09 | S1 | "Weeks 1–14": every dated artefact (8 commits, 13:53–15:18 IST; RESEARCH_LOG; run IDs; DB) is from 2026-11-07. |
| F-10 | S1 | "repair & rollback on 20 FLEURS clips": there were 0 autonomous repair attempts on the 40 FLEURS jobs. The single autonomous repair is on a 0.6 s "En fait," segment, and the only rollback was manually triggered. |
| F-11 | S1 | D4 "translation adequacy" is only an empty-text check in production. `bt_chrf` is NULL in every quality report. |

## 4. Four-way ledger
- **Verified facts (key):**
  - ffmpeg 9.0.2; torch 2.6.0 on Python 3.11.5 with MPS; Python 3.12.16 / uv 0.13.6.
  - LSL tar MD5 = GCS md5Hash; 10/10 FLEURS SHA-256 = HF LFS oids; 960 LSL manifest rows with 0 missing.
  - 20 dev clips are FLEURS validation, with gold transcripts and translations matching.
  - 32/32 tests pass; 86 % coverage; ruff clean.
  - Pilot WER/chrF/CER recompute (jiwer, sacrebleu, re-implemented normaliser).
  - E0 values recompute from rows.jsonl.
  - Seg-4 repair reproduced; seed sensitivity correct; kill test → FAILED with reason.
  - D1 evaluator is MMS-CTC; no production mocks. 45 claims in total (`claims_register.csv`).
- **Assumptions:**
  - The bugs in bugs.md were real but fixed before the first commit.
  - Literature rows other than those cross-checked are accurate.
  - Licences in MODEL_CARDS are correct.
  - LSL dev/test speakers are disjoint.
- **Limitations:**
  - Pilot n=20 (FLEURS) and n=8 (E0), with no confidence intervals. The pilot is labelled "PILOT — dev split, not a research result" (good).
  - The repair loop has n=1 autonomous repair.
  - The offline run proves local inference only while models are cached; network not monitored.
- **Unresolved:**
  - Citation authenticity of 119 stream rows: needs §4 re-run.
  - Gap status: needs §5 search.
  - Licences: needs model-card checks.
  - Generated NC-model audio committed to git history: needs a licence decision before any public push.

## 5. Research-gap verdicts
External search NOT AUDITED. Internally, report Gaps 1–2 are contradicted by the project's own research_gap.md. A′ (G1+G2) is falsifiable as written but unchecked. The dataset gap is UNSUPPORTED (Stream 8 deferred). The plan lacks random-at-matched-budget and oracle baselines, and the report's WP4 drops B2–B4.

Honest novelty statement: *"Phase-1 implements an already-published style of detect–regenerate–verify loop. The proposed Phase-2 attribution-driven, budgeted multi-action policy is a candidate contribution that has not yet survived an adversarial literature search."*

## 6. Results integrity
- **Reproduced:**
  - pilot fr WER 4.45 %, chrF 65.94, CER 5.92 % (exact);
  - hi WER 4.45 %;
  - hi CER/chrF differ (9.57 % / 57.86) only because a manual edit to `fleurs_val_1556_hi` was made after the pilot (DB row timestamps), so the current DB state differs;
  - E0 Chatterbox timings, RTF, 4.80× and 134.3 %;
  - seg-4 CER 0.5714→0.0;
  - 32 tests and 86 % coverage.
- **Not re-measured:** the 11.32× caching benchmark (values present in pilot_metrics.json; matching DB projects exist) and the RSS figures.
- **No raw data:** T22 CERs 0.036/0.015 (F-02); the NLLB "25–45 % syllable expansion" claim; completion percentages (no weight table).

## 7. Citation integrity
Checked 7 references by internal consistency only: 5 CONTRADICTED and 2 not in the verified base. Primary-source checks: 0. An extrapolated failure rate cannot be computed (NOT AUDITED). Hygiene: the CSV lacks `verified_via` / `access_date` columns.

## 8. Report and slides readiness — what an examiner could successfully challenge today
1. T22 numbers versus the actual test file.
2. The Fig 4.1 provenance.
3. Guide-paper authorship (the supervisor will know their own papers).
4. "123 peer-reviewed".
5. "0 test reads".
6. "Weeks 1–14" versus git history.
7. G-1 "resolved".
8. The 79.5 % CER claim.
9. "repair on 20 FLEURS clips".
10. D4 adequacy.

## 9. Remediation order
See `remediation_plan.md`: S0 (F-02, F-01, F-03; ~5–8 h [ESTIMATE]) → S1 (F-04–F-11 and baselines; ~8–10 h [ESTIMATE]) → S2/S3 (~8 h [ESTIMATE]) → re-run the NOT AUDITED sections after 17:20 IST.

## 10. Owner decisions needed
- **D1 — Bug evidence.** (a) Reproduce for real on a scratch branch, or (b) relabel the figures as illustrations. *Recommend (a).*
- **D2 — G-1.** (a) Record it as NOT MET and pivot to non-speaker-conditioned dubbing, or (b) re-run a speaker-conditioned TTS pilot with an E4 budget. *Recommend (a) now, (b) in Phase-2.*
- **D3 — Timeline.** (a) Replace the week mapping with real dates, or (b) provide out-of-repo evidence of earlier work. *Recommend (a) unless (b) exists.*
- **D4 — D4 detector.** (a) Implement back-translation chrF with a dev-calibrated threshold, or (b) rename it "empty-translation guard". *Recommend (b) for Phase-1 honesty, (a) in Phase-2.*
- **D5 — Committed generated audio and test transcripts in git.** (a) Purge from history before any public push, or (b) keep the repo private. *Recommend (b) now, decide (a) before publishing.*
