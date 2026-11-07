# OMNICAST — Literature Review (Phase 0)

Status: Phase 0 complete as of 2026-11-07. Machine-readable matrix: [`literature_review.csv`](literature_review.csv), with 119 unique papers. Per-stream evidence, narratives and the exact search queries are in [`literature_review/raw/`](literature_review/raw/).

## 1. Method

| Item | Detail |
|---|---|
| Search date | 2026-11-07 |
| Search tool | Web search, plus direct fetching of publisher pages (arXiv, ACL Anthology, ISCA Archive, PMLR, OpenReview, NeurIPS proceedings, IEEE metadata via Crossref/OpenAlex) |
| Streams | (1) long-form speech generation and TTS; (2) automatic dubbing, S2ST, S2TT and duration-aware MT; (3) quality evaluation and QC; (4) adaptive repair, verifier-guided regeneration and quality-aware orchestration (run adversarially, to try to disprove novelty); (5) datasets; (6) pretrained models |
| Inclusion | Topical relevance to areas A–Z of the master brief; peer-reviewed work preferred; preprints kept but labelled |
| Verification | Every row was opened on its official page. 119/119 rows are `VERIFIED`. Fields that could not be confirmed inside a verified row are marked UNVERIFIED in the row itself. The lead researcher spot-checked the novelty-critical papers independently; see `RESEARCH_LOG.md`. |
| Results field | Contains only numbers read on the paper page. Otherwise it says "see paper (not extracted)". |
| Dedup | Normalised-title match ([`scripts/merge_literature.py`](../scripts/merge_literature.py)). 10 papers were found by more than one stream. |

Composition: 90 peer-reviewed, 24 preprints, 5 with venue unknown.

Overlap labels (relative to the *original* candidate contribution):

| Overlap label | Count |
|---|---|
| Confirmed overlap | 2 |
| Partial overlap | 44 |
| Potential gap | 17 |
| Unclear | 4 |
| No supporting evidence | 52 |

**Limitations of this review.**
- The search used general web search plus publisher pages. No Semantic Scholar or Google Scholar citation-graph crawl was run, so forward-citation coverage is limited to what searches surfaced.
- 2026 venues (Interspeech 2026, EMNLP 2026, NeurIPS 2026 workshops) may be under-indexed.
- Some IEEE and AAAI pages were bot-blocked. Those venues and DOIs were confirmed via Crossref, OpenAlex or Underline instead.
- Absence of a paper in our searches is **not** evidence that no such paper exists.

## 2. Findings by area

### 2.1 Long-form speech generation and TTS (areas A, B, K, O)
- **Long-form generation is an active, benchmarked topic.**
  - SpeechSSM with LibriSpeech-Long (ICML 2025) generates and evaluates multi-minute speech.
  - LFSBench ("Comprehensive Benchmarking of Long-Form Speech Generation in Diverse Scenarios", Findings ACL 2026) has 1,101 samples, 17 scenarios and 7 automated metrics, including sliding-window timbre consistency. The arXiv v1 of the same paper calls the benchmark "SwanBench-Speech".
- **Cross-sentence / paragraph context for prosody and style is well studied** (ParaTTS, CUC-VAE, ContextSpeech, cross-utterance BERT, context-aware memory). Recent training-free long-form inference methods also exist (MagpieTTS-LF, "Speaking Longer Than Learned").
- **Cross-segment consistency is already measured for monolingual TTS.**
  - MagpieTTS-LF measures prosodic boundary discontinuity and per-position speaker similarity.
  - LACI uses windowed speaker similarity (wSIM).
  - LFSBench measures timbre consistency.
- **Long-form failure modes are documented**: skipping, repetition and attention collapse. LACI ("Taming Long-form Text-to-Speech", arXiv Sep 2026) detects them online and rolls back.

### 2.2 Dubbing, S2ST, S2TT, duration-aware MT (areas D, E, F, G, L, M)
- **Isochrony and length control is a mature subfield.** Examples: Federico et al. 2020; Lakew et al. ICASSP 2022; the IWSLT 2022 isometric task; the IWSLT 2023/2024 dubbing tracks; VideoDubber; SSPO (ACL 2025); HOMURA (2026).
- **Candidate selection in dubbing already exists.** The HW-TSC IWSLT 2024 system reranks multiple outputs by lip-sync error (LSE-D) and CER. Won et al. (EMNLP 2025 demo) iterate an LLM rewrite towards a phoneme budget, deliberately avoiding repeated TTS.
- **Document context in speech translation**: DoCIA (Findings ACL 2025) adds an agent with an accept/reject gate for refinements, text-side only.
- **Evaluation of S2ST**: "Benchmarking Speech-to-Speech Translation Models" (Findings EMNLP 2026) evaluates 46 metrics across 8 dimensions on ten language pairs from FLEURS and CVSS. Stream 2 reports that its limitations section states long-form voice drift and cumulative timing are not captured. Only the abstract was re-checked by the lead researcher.
- **Dubbing benchmarks are sentence- or clip-level.** No dubbing or S2ST system found measures or controls cross-segment drift in long-form output.

### 2.3 Quality evaluation and QC (areas P, Q, R, S, T)
- **MOS predictors are unreliable per utterance and outside English.**
  - TTSDS2 (arXiv 2506.19441, Table 3, re-checked) reports Spearman ρ with MOS of −0.12 to 0.51 for UTMOS and −0.32 to 0.05 for NISQA across four conditions.
  - VMC2023's French tracks and the S2ST benchmark above show similar failures.
  - Implication: MOS predictors **cannot** be used as per-segment naturalness scores in OMNICAST.
- **ASR round-trip WER/CER has documented pitfalls.**
  - Selector and evaluator from the same ASR family inflate measured gains (Yu & Kang, ICML 2026 workshop).
  - Normalisation distorts multilingual WER ("What is lost in Normalization?", EMNLP 2024).
  - Whisper hallucinates on non-speech audio (Careless Whisper, FAccT 2024; ICASSP 2025).
  - ASR confidence is overconfident in noise (ASRU 2025).
- **Speaker-similarity cosine is a confounded proxy**: segment length, noise and channel all shift the score (Interspeech 2022; SSW 2025). Its validity across languages for the same voice is untested in the papers found.
- **MT quality estimation**: CometKiwi (reference-free) and xCOMET (span-level) are the established tools. Per stream 3, xCOMET detects hallucination well but localises error spans poorly. Uncertainty-aware COMET (Findings EMNLP 2021) and uncertainty-aware MOS (Interspeech 2024) provide confidence estimates.

### 2.4 Adaptive repair, regeneration, orchestration (areas S, T, U, V, W, X, Z)
- **Verifier-guided TTS (best-of-N or search with ASR and speaker-similarity verifiers) is established** (Llasa, 2025). Different verifiers trade off against each other ("Refinement Buys Intelligibility, Search Buys Identity", NeurIPS 2026 workshop).
- **Localised detect → mask → regenerate → re-verify is published**: Vox-Evaluator (AAAI 2026) for TTS, and a similar method for video-to-audio insertion hallucinations (2025).
- **Critic-triggered regeneration inside a multi-agent long-form audio system is published** (AuDirector, Interspeech 2026), including human refinement.
- **Quality-estimation-driven selective correction and compute-aware deferral is established in MT.** Examples: Quality-Aware Decoding (NAACL 2022), Quality-Aware Translation Models (ACL 2024), LLMRefine, TEaR, the WMT25 QE-informed correction task, and "Translate Smart, not Hard" (EMNLP 2025). Farooq & Kanojia (arXiv Oct 2026) apply a QE gate inside an S2ST pipeline, correcting the MT stage only.
- **Error attribution across cascade stages exists only for two stages**: ASR vs MT (Le et al. 2016; Dou et al. 2025).
- **Uncertainty estimation for audio LLMs has been benchmarked** (Kuan et al. 2026), but no paper found routes speech-generation segments to human review on calibrated uncertainty.

### 2.5 Datasets and models
See [`../datasets/documentation/dataset_feasibility_report.md`](../datasets/documentation/dataset_feasibility_report.md) and [`literature_review/raw/model_audit.md`](literature_review/raw/model_audit.md). Their implications are summarised in [`PHASE0_VERDICT.md`](PHASE0_VERDICT.md).

## 3. Discrepancies found inside source papers (recorded, not resolved)
- **Vox-Evaluator**: failure-rate baseline is 12% in the text vs 14% in the table. The CSV records the table value.
- **Qwen3-TTS**: long-form WER differs between text and table.
- **MagpieTTS-LF**: the test-set description differs between MLS and HiFiTTS.
- **LFSBench**: the benchmark name differs between the ACL Anthology abstract (LFSBench) and arXiv v1 (SwanBench-Speech).
- **HW-TSC IWSLT 2024**: page numbers differ between the Anthology page (12–16) and the PDF header (60–64).
