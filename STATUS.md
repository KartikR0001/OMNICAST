# OMNICAST Project Status (`STATUS.md`)

Last updated: 2026-11-07

## Current Phase
- **Phase 0 (Literature Review, Gap Analysis, Feasibility Verdict):** `COMPLETE` (119 verified papers in `research/literature_review.csv` + 4 supervisor-provided guide papers analysed in `research/literature_review/guide_papers_analysis.md`).
- **Phase 0b (Environment, Data Acquisition, Model Wrappers, E0 Pilot):** `IN PROGRESS` (Part A closeout).
  - `A1` Baseline commits: `.gitignore` updated; awaiting local commit execution after manifest build completes.
  - `A2` `_git_tree` live-index mutation bug: **FIXED** in `experiments/runlog.py` using temporary `GIT_INDEX_FILE`; 2 regression tests passing in `tests/test_runlog.py`; documented in `review/phase1/bugs.md`.
  - `A3` FLEURS & LibriSpeech-Long acquisition + manifests: **10/10 FLEURS shards** (`en_us`, `hi_in`, `fr_fr`, `de_de`, `es_419` × `validation`, `test`) SHA-256 verified against HF Git-LFS; LibriSpeech-Long v0_1 (960 FLAC files) verified; `data_class` column and `FixtureInManifestError` guard added with passing unit test (`test_manifest_fixture_path_guard`).
  - `A4` Uninterrupted smoke test: Pending manifest build completion.
  - `A5` E0 pilot (Gate G-1): Pending A4.
  - `A6` Literature streams 7–8 deferral: **LOGGED BELOW**.

---

## Deferred Items (Task A6 — Post-Review)

Per the Phase-1 build plan, the following two Phase-0b follow-up literature streams are **explicitly deferred until after the REVA Phase-1 Review**:

1. **Stream 7 — Gate G-3 Novelty Citation Crawl:**
   - **Exact Scope:** Forward and backward citation graph traversal starting from the four closest prior-art papers—*Vox-Evaluator* (AAAI 2026, arXiv:2510.20210), *LACI: Taming Long-form TTS* (arXiv:2609.16989), *AuDirector* (Interspeech 2026), and *Farinhas et al.* (EMNLP 2025)—across Semantic Scholar, OpenAlex, andlate-2026 proceedings (Interspeech 2026, EMNLP 2026, NeurIPS 2026 Audio Workshops) to verify whether any newly indexed late-2026 paper combines per-segment multi-stage error attribution (`G2`) with budget-constrained heterogeneous cross-stage repair (`G1`).
   - **Why Deferred:** Phase-1 implements a rule-based v0 repair loop for the engineering review; Direction A′ is scheduled for Phase-2.

2. **Stream 8 — Long-Form Speech Translation Datasets with Human References & Long-Form ST Literature:**
   - **Exact Scope:** Audit of candidate multi-minute speech-to-text / speech-to-speech corpora with human reference translations (including *mTEDx*, *Europarl-ST*, *MuST-C v2/v3* talk-level joins, *IWSLT* long-form tracks, and checking whether *FLoRes / FLEURS* sentence IDs can be joined into contiguous source-article paragraphs with preserved speaker continuity) plus verification of any release URL for *LongSpeech* (arXiv:2601.13539).
   - **Why Deferred:** Phase-1 uses 20 `FLEURS` validation clips (`datasets/manifests/phase1_dev.csv`) and 1 `LibriSpeech-Long dev-clean` recording; long-form reference-backed evaluation (`E5`) is a Phase-2 milestone.

---

## Gate G-1 (TTS Feasibility — E0 Pilot Recommendation)
- **Status:** `PENDING A4/A5 EXECUTION` (will be updated with measured RTF, peak RSS, ASR WER, and TTS round-trip CER upon completion of `smoke.py` and `e0_pilot.py`).
