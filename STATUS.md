# OMNICAST Project Status (`STATUS.md`)

Last updated: 2026-11-07

## Current Phase
- **Phase 0 (Literature Review, Gap Analysis, Feasibility Verdict):** `COMPLETE` (`123` verified papers in `research/literature_review.csv`, including the 4 supervisor-provided guide papers *WhisperX*, *LongSpeech*, *MultiAct*, and *ZeST* analyzed in `research/literature_review/guide_papers_analysis.md`).
- **Phase 0b (Environment, Data Acquisition, Model Wrappers, E0 Pilot — Part A):** `COMPLETE`
  - `A1` Baseline commits: `9d3e75e` (Phase 0 docs) and `f3ea168` (Phase 0b code & manifests).
  - `A2` `_git_tree` live-index mutation bug: **FIXED** in `experiments/runlog.py` using temporary `GIT_INDEX_FILE`; 2 regression tests passing in `tests/test_runlog.py`; documented as Bug 1 in `review/phase1/bugs.md`.
  - `A3` FLEURS & LibriSpeech-Long acquisition + manifests: **10/10 FLEURS shards** (`en_us`, `hi_in`, `fr_fr`, `de_de`, `es_419` × `validation`, `test`) SHA-256 verified; `LibriSpeech-Long v0_1` (`960` FLAC files) verified; `datasets/manifests/phase1_dev.csv` (20 `FLEURS en_us validation` clips, seed `20261107`) extracted to `datasets/derived/phase1_dev_wavs/`.
  - `A4` Uninterrupted smoke test: **COMPLETE** (`experiments/results/20261107T082443Z_A4_smoke/summary.json`).
  - `A5` E0 pilot (Gate G-1): **COMPLETE** (`experiments/results/20261107T083326Z_E0_pilot/` and `experiments/results/metrics.json`).
  - `A6` Literature streams 7–8 deferral & `MODEL_CARDS.md`: **COMPLETE**.
- **Phase 1 Complete Build (Parts B–H — REVA Phase-1 Review Pack, 70% Overall Project Completion):** `COMPLETE`
  - **Part B (Design Pack):** `design/requirements.md` (`R1`–`R12`), `design/system_design.md`, `design/detailed_design.md`, `design/design_decisions.md`, `design/traceability.csv`, `design/v1/*.{mmd,svg,png}` (frozen), and `design/as_built/*.{mmd,svg,png}`.
  - **Part C & Part D (Checkpoints C1, C2, C3):**
    - `checkpoint-c1` (`5d91cc1`, `32%`): Module-1 (`pipeline/ingest.py`, `pipeline/segmenter.py`, `pipeline/reconstruct.py`, `ai/registry.py`, `ai/tts/mms_tts.py`, `cli.py`) + C1 evidence in `review/phase1/screenshots/c1/`.
    - `checkpoint-c2` (`e2e3fb2`, `54%`): Module-2 (`quality/detectors.py`, `quality/policy.py`, `quality/repair.py`, `config/quality.yaml`) + 40-job `FLEURS validation` batch + 2-job `LibriSpeech-Long dev-clean` (`128104_0001.flac`, `64.90s`) + `review/phase1/pilot_metrics.json` + C2 evidence in `review/phase1/screenshots/c2/`.
    - `checkpoint-c3` (`71a9bdc`, `70%`): FastAPI web application + interactive waveform review studio (`app/`) + 6 live UI screenshots in `review/phase1/screenshots/c3/` + bug before/after screenshots.
  - **Part E (Automated Test Suite & Coverage):** **32 / 32 tests passing (`100%`)** in `45.41s`, **`86%` statement coverage** across `pipeline`, `quality`, and `app` (`review/phase1/junit.xml`, `review/phase1/test_report.txt`, `review/phase1/coverage.txt`, `review/phase1/testcases.csv`).
  - **Parts F, G, H (Review Deliverables & Viva Pack):** Generated and verified `review/phase1/OMNICAST_Phase1_Report.docx`, `review/phase1/OMNICAST_Phase1_Presentation.pptx`, `review/phase1/number_trace.csv`, `review/phase1/viva_prep.md`, `review/phase1/bugs.md`, `review/phase1/improvement.md`, `review/phase1/integration.md`, `review/phase1/deviations.md`, and `review/phase1/checkpoints.md`.

---

## Gate G-1 (TTS Feasibility — E0 Pilot & Phase-1 Dev Batch Verdict)
- **Status:** `RESOLVED & VERIFIED`
- **Empirical Findings (`experiments/results/metrics.json` & `review/phase1/pilot_metrics.json`):**
  1. `ChatterboxTTS` (`ResembleAI/chatterbox` in `.venv-tts`): Combined peak RSS `8.523 GB` (`5.265 GB` main + `3.258 GB` worker, well within the `18 GB` budget). However, mean synthesis time is `31.63s` (`RTF = 3.81`) for Hindi and `47.35s` (`RTF = 3.07`) for French, and French sentences `1514` and `1531` exhibited alignment token-`6486` repetition loops (`dur_ratio = 3.52` and `4.80`, `inloop CER = 86.5%` and `134.3%`).
  2. `MMSTTS` (`facebook/mms-tts-hin`, `facebook/mms-tts-fra`, non-autoregressive VITS): Synthesizes in `0.48s–0.73s` (`RTF ≈ 0.09`) with zero alignment tail loops (`mean CER = 9.90%` in Hindi, `5.92%` in French across 20 `FLEURS validation` clips).
  3. **Engineering Verdict:** Set `MMSTTS` as the default batch TTS provider in `config/models.yaml` while retaining `ChatterboxTTS` in `ModelRegistry` as a selectable zero-shot voice-cloning engine, and use `ModelRegistry` warm caching (`11.32×` end-to-end speedup: `53.578s → 4.734s`).

---

## Deferred Items (Task A6 — Post-Review / Phase-2)

Per the Phase-1 build plan, the following two literature streams and the **Direction A′** learned attribution study are scheduled for **Phase-2**:

1. **Stream 7 — Gate G-3 Novelty Citation Crawl:** Forward/backward citation traversal from *Vox-Evaluator* (AAAI 2026), *LACI* (arXiv:2609.16989), *AuDirector* (Interspeech 2026), and *Farinhas et al.* (EMNLP 2025).
2. **Stream 8 — Long-Form Speech Translation Datasets with Human References:** Audit of *mTEDx*, *Europarl-ST*, *MuST-C*, and contiguous *FLoRes/FLEURS* article joins for Phase-2 long-form evaluation (`E5`).
3. **Phase-2 Direction A′ Research Contribution:** Oracle stage-substitution dataset generation (`WP1`), learned stage-attribution classifier (`WP2`), budgeted repair knapsack (`WP3`), and single-shot held-out evaluation on `FLEURS test` and `LibriSpeech-Long test-clean` (`WP4`).
