# OMNICAST — Phase 0 Research Verdict

Date: 2026-11-07. Author: lead researcher (AI-assisted). This document covers deliverables 4.8 (1)–(13) of the master brief.

| # | Deliverable | Location |
|---|---|---|
| 1 | Literature review | [`literature_review.md`](literature_review.md) |
| 2 | Comparison matrix | [`literature_review.csv`](literature_review.csv) (119 verified papers) |
| 3 | Existing-system comparison | [`research_gap.md`](research_gap.md) §3 |
| 4 | Dataset availability | §3 below; [`../datasets/documentation/dataset_feasibility_report.md`](../datasets/documentation/dataset_feasibility_report.md) |
| 5 | Gap analysis | [`research_gap.md`](research_gap.md) §1–2 |
| 6–7 | Ranked directions, recommendation | [`research_gap.md`](research_gap.md) §4–5 |
| 8–9 | Research questions, hypotheses | §1–2 below |
| 10 | Mathematical formulation | §4 below |
| 11 | Experiment design | §5 below |
| 12 | Feasibility | §6–7 below |
| 13 | Go/no-go | §9 below |

Nothing in this document is an experimental result. Every outcome is **NOT YET EVALUATED**.

---

## 1. Research questions (refined from brief Part 10)

The original RQ1–RQ6 were refined in light of the literature. "Does context-aware chunking help?" (old RQ2) is already answered for monolingual TTS, so it is dropped as a primary question. "Segment-level vs whole-file detection" (old RQ3) is kept and sharpened as RQ1.

| ID | Question |
|---|---|
| **RQ1** | How accurately do segment-level automatic detectors identify defects in cascaded translated synthetic speech? Detectors: ASR round-trip CER, reference-free MT QE, windowed speaker similarity, timing deviation, DNSMOS. Defects are measured against reference-derived labels and a human-annotated subset, per target language. |
| **RQ2** | Can the pipeline stage responsible for a defect (ASR, MT, segmentation, TTS) be inferred from detector evidence alone, as validated by oracle substitution of gold stage outputs? |
| **RQ3** | Does an attribution- and uncertainty-driven policy over heterogeneous corrective actions reach a better quality–compute frontier than four baselines: a fixed pipeline, uniform best-of-N, full regeneration and single-action repair? |
| **RQ4** | In long-form output, does selective repair with neighbour-aware verification keep cross-segment continuity (speaker drift, boundary prosody, cumulative timing) at least as good as full regeneration? |
| **RQ5** | How do RQ1–RQ4 outcomes vary across target languages, including one Indic language? |

## 2. Hypotheses (falsifiable; to be retained or rejected on evidence)

All thresholds and margins below are set on the **dev** split before the test split is touched. They are recorded in `experiments/configs/` with a commit hash.

| ID | Hypothesis | Test |
|---|---|---|
| H1 | Defect-detection quality differs by detector and by language. In particular, MOS-style predictors have lower segment-level AUROC than ASR round-trip CER for content defects. | Per-detector AUROC / AUPRC with bootstrap 95% CIs vs reference-derived labels |
| H2 | A classifier over detector features predicts the oracle-attributed stage above the majority-class baseline. | Macro-F1 vs majority baseline; permutation test |
| H3 | At equal compute, the policy resolves more defects (with no regression on other dimensions) than uniform best-of-N. Or, at equal resolved-defect rate, it uses less compute than full regeneration. | Paired comparison per segment; McNemar / Wilcoxon signed-rank; Holm correction; Pareto curves |
| H4 | Neighbour-aware verification lowers seam-discontinuity regressions compared with verification without neighbour checks. | Ablation; paired test on seam metrics |
| H5 | Gains, if any, are not uniform across languages. | Per-language effect sizes with CIs; language × system interaction |

A null or negative result on H3 is a reportable outcome. In particular, the policy may fail to beat "uniform best-of-N with an ASR verifier".

## 3. Dataset selection matrix (brief §5.2)

Status comes from [`dataset_feasibility.csv`](../datasets/registry/dataset_feasibility.csv). "Training" is "No" everywhere because **no model will be trained or fine-tuned** in the core study. "Validation" means calibration of thresholds and attribution.

| Dataset | Task in OMNICAST | Training | Validation | Testing | Licence verified | Status |
|---|---|---|---|---|---|---|
| FLEURS (en_us, hi_in, fr_fr, de_de, es_419) | Short-form track: gold source transcripts plus n-way-parallel human translations; RQ1–RQ3, RQ5 | No | Yes (dev split) | Yes (test split) | Yes, CC BY 4.0 | USABLE |
| LibriSpeech-Long (test-clean / dev-clean) | Long-form track: gold English transcripts; RQ4; ASR on long audio | No | Yes (dev-clean) | Yes (test-clean) | Yes | USABLE |
| LibriTTS-R test-clean | Consented-corpus reference voices for TTS speaker prompts | No | — | Voice prompts only | Yes, CC BY 4.0 | USABLE |
| AMI (BUT test list, Mix-Headset) | App module: diarization evaluation (DER/JER) | No | No | Yes | Yes, CC BY 4.0 | USABLE |
| IndicVoices (hindi valid) | Indic ASR robustness on spontaneous speech (app + RQ5 supplement) | No | No | Yes | Yes, CC BY 4.0, gated auto | USABLE_WITH_CONDITIONS |
| Common Voice v27 (hi) | Optional ASR supplement | No | No | Optional | Yes, CC0 + MDC ToS | USABLE_WITH_CONDITIONS |
| CoVoST 2 | Not used | — | — | — | Conflict (CC0 vs CC BY-NC) | UNVERIFIED |
| VoxConverse | Not used (audio unavailable) | — | — | — | — | BLOCKED |
| IndicVoices-R | Not used until licence resolved | — | — | — | Conflict (CC BY 4.0 vs AIKosh CC BY-ND 4.0) | **BLOCKED** |
| MLS, LibriSpeech, LibriTTS | Reserve; not needed for core study | — | — | — | Yes | USABLE |

**Leakage controls.**
- FLEURS dev is used for calibration and test only for final evaluation; FLEURS speaker splits are disjoint.
- FLoRes sentences may be in MT/LLM pretraining data. This contamination cannot be ruled out, would lower measured MT defect rates, and will be reported as a limitation.
- TTS speaker prompts never come from the same LibriSpeech chapter or speaker as any LibriSpeech-Long evaluation text. Prompt provenance is logged.
- No test-set result is used to set any threshold.

**Long-form multilingual limitation.** No verified corpus offers long-form audio *with* human reference translations under a usable licence. mTEDx exists but is CC BY-NC-ND, and its suitability is UNVERIFIED. The design therefore splits into two tracks:
- **Short-form track (FLEURS).** Full references are available, so it carries the ground-truth claims for RQ1–RQ3.
- **Long-form track (LibriSpeech-Long, English → targets).** Only source references exist. It carries RQ4 with reference-free MT signals plus a human-rated subset.

Open item, to verify in Phase 0b: whether FLEURS/FLoRes sentence IDs allow grouping consecutive sentences from the same source article into multi-sentence documents.

## 4. Mathematical formulation (preliminary)

**Segments.** A job is an ordered sequence of segments S = (s_1, …, s_n), with

  s_i = (x_i^src, t_i^asr, t_i^mt, x_i^tts, z_i, a_i, m_i)

- x_i^src: source audio
- t_i^asr: ASR transcript
- t_i^mt: translation
- x_i^tts: synthesised audio
- z_i: speaker/language metadata
- a_i: alignment and durations
- m_i: model versions, seeds and settings

**Detectors.** Detectors k ∈ {1..K} produce raw scores q_ik ∈ ℝ ∪ {⊥}, where ⊥ means *unavailable or invalid* (e.g. wrong language, too short). It is never imputed. Each detector is calibrated per language ℓ on dev data into a defect probability

  p_ik = σ_{k,ℓ}(q_ik)  (isotonic or Platt; calibration quality reported as ECE)

**Stage attribution.** Over G = {ASR, MT, SEG, TTS, NONE}:

  π_i(g) = P(g | p_i1..p_iK, z_i)

π_i is fitted on dev labels from oracle substitution (§5.2). Attribution uncertainty is u_i = H(π_i) / log|G| (normalised entropy). Detector disagreement is reported as a secondary uncertainty signal.

**Actions.** 𝒜 = {ACCEPT, REGEN_TTS, RETRANSLATE, RECHUNK, REALIGN, HUMAN_REVIEW, FAIL_WITH_REASON}. Each action a has:
- a measured cost c(a, s_i) in seconds of wall-clock compute on the reference machine;
- an empirical success rate r(a, g) = P(defect resolved ∧ no regression | true stage g, action a), estimated on dev.

Success is defined as *defect resolved with no regression*, so no weighted sum of unrelated metrics is needed (brief §11.4).

**Utility and policy.** U(a | s_i) = Σ_g π_i(g) · r(a, g) − λ · c(a, s_i)

  π(s_i) =
  - ACCEPT        if max_k p_ik < τ_acc
  - HUMAN_REVIEW  if u_i > τ_u and human budget H not exhausted
  - argmax_a U(a | s_i)  otherwise

**Global budget.** Σ_i c(a_i, s_i) ≤ B. This is allocated greedily by U/c across flagged segments (a fractional-knapsack approximation, documented as a heuristic, not an optimum).

**Verification.** A candidate correction s_i′ is accepted iff both hold:
1. For every available detector k: p_ik′ ≤ p_ik + ε_k, and the triggering detector's p falls below τ_acc.
2. Seam metrics with s_{i−1} and s_{i+1} (speaker-embedding distance at the boundary, pause/energy discontinuity, cumulative timing drift) do not degrade by more than ε_seam.

Otherwise the correction is rolled back and the next action is tried, up to retry limit R_max and per-segment cost cap. If those are exhausted, the segment goes to HUMAN_REVIEW or FAIL_WITH_REASON. Original and corrected versions are both retained.

**Evaluation independence.** The detectors inside π (e.g. Whisper-family ASR, ECAPA) are disjoint in model family from the evaluators used to report results (e.g. a non-Whisper ASR, WeSpeaker; reference-based COMET vs in-loop CometKiwi). This follows Yu & Kang (2026).

## 5. Experiment design

### 5.1 Systems
| System | Description |
|---|---|
| B0 Fixed | ASR → MT → TTS, one pass, fixed sentence segmentation, no correction |
| B1 Context | B0 plus neighbouring-sentence context in MT and TTS prompt |
| B2 Best-of-N | Uniform N TTS samples per segment, pick by in-loop ASR CER (N swept for the compute axis) |
| B3 Full-regen | If any segment is flagged, regenerate the whole job (or chunk) |
| B4 Single-action repair | Flagged → REGEN_TTS only, with verification (Vox-Evaluator / AuDirector-style analogue, *re-implemented*, not their code) |
| P Proposed | Full policy (§4) |

All systems share models, hardware, seeds policy and evaluators. Differences are logged.

### 5.2 Ground-truth construction without fabrication

**Per-stage reference-based defect labels** use only gold data shipped with FLEURS:
- ASR defect: WER(t^asr, gold source transcript) > θ_asr.
- MT defect: reference-based COMET(src_gold, t^mt, gold reference translation) < θ_mt, or an xCOMET critical error.
- TTS defect: CER(ASR_eval(x^tts), t^mt) > θ_tts. The TTS input text is the reference here, and ASR_eval is from the held-out family.
- Timing defect: |dur(x^tts) − dur(x^src)| / dur(x^src) > θ_dur.

**Oracle-substitution attribution** for each segment with a defective final output (RQ2):
1. Replace t^asr with the gold transcript and re-run MT+TTS with fixed seeds. If the defect clears, label ASR.
2. Otherwise replace t^mt with the gold reference translation and re-run TTS with a fixed seed. If it clears, label MT.
3. Otherwise re-sample TTS with k seeds. If any clears, label TTS-stochastic; else TTS-systematic.
4. Segmentation: compare against gold sentence boundaries (FLEURS is sentence-segmented). Re-chunking tests use LibriSpeech-Long.

These labels are derived from real references and controlled re-runs. They are not model-invented annotations. Their own limitation, that the order of substitution matters, is reported.

**Human subset.** A stratified sample is rated blind by human listeners (content correctness, naturalness MOS, speaker similarity), with randomised order and inter-rater agreement (Krippendorff's α). This requires participants, informed consent and, if your institution requires it, ethics approval. These are **owner actions**, and no ratings will be generated synthetically.

### 5.3 Experiments
| ID | Purpose | Data | Output |
|---|---|---|---|
| E0 | Model pilot: RTF, peak memory, failure rate, language coverage on M3 Pro | ≈50 FLEURS dev clips per language | Model selection evidence |
| E1 | Defect census: per-stage defect rates under B0 | FLEURS dev | Go/no-go gate (§9) |
| E2 | RQ1: detector validity | FLEURS dev → test | AUROC/AUPRC, ECE per detector × language |
| E3 | RQ2: attribution | FLEURS dev (fit) → test | Macro-F1, confusion matrix |
| E4 | RQ3: policy vs B0–B4 | FLEURS test | Quality–compute Pareto curves; paired tests |
| E5 | RQ4: long-form continuity | LibriSpeech-Long test-clean subset → hi/fr/de/es | Seam / drift metrics, human subset |
| E6 | Ablations | as E4/E5 | Remove: attribution, uncertainty/deferral, neighbour verification, each detector |
| E7 | Human evaluation | stratified subset | MOS, correctness, α |

**Statistics.**
- The experimental unit is the segment for short-form and the job for long-form.
- Paired tests (Wilcoxon / McNemar) with Holm correction.
- Bootstrap 95% CIs (10,000 resamples, clustered by speaker or document where applicable).
- Effect sizes are reported alongside p-values. α = 0.05 is pre-declared.

**Reproducibility.** Each run gets an ID, config, commit hash, seeds, dataset manifest hash, hardware string, raw outputs and logs, all under `experiments/results/<run_id>/`. Runs are never overwritten.

## 6. Model feasibility summary (from [`model_audit.md`](literature_review/raw/model_audit.md))

| Task | Pilot candidates (research use) | Key constraint |
|---|---|---|
| ASR (in-loop) | Whisper large-v3 / turbo via mlx-whisper or whisper.cpp | Runs on Apple Silicon (documented) |
| ASR (held-out evaluator) | A non-Whisper family, e.g. IndicConformer / MMS / OWSM | Pick by pilot; must differ from the in-loop family |
| VAD | Silero VAD (MIT) | — |
| Diarization (app) | pyannote community-1 (CPU) | Gated; MPS failures reported |
| MT | IndicTrans2 (MIT, gated); NLLB-200 distilled (NC, research only) | — |
| MT QE (in-loop) | CometKiwi-22 (NC, gated) | Research use only |
| MT eval (held-out) | Reference-based COMET-22 / xCOMET | — |
| TTS | Pilot decides: Indic Parler-TTS, IndicF5, XTTS-v2 (Hindi research baseline, CPML NC incl. outputs), MLX-ported models | Maya 2 Native: card says CUDA-only, so NOT runnable here unless verified. TTS is the biggest feasibility risk. |
| Speaker similarity | WeSpeaker ResNet34 (eval), ECAPA (in-loop) | Never use ECAPA to evaluate a TTS model that uses ECAPA internally |
| Acoustic | DNSMOS P.835 (ONNX, CPU) | Not validated on Indic speech; use as an artifact flag only |

## 7. Technical feasibility

| Factor | Assessment |
|---|---|
| Compute | M3 Pro, 18 GB, no CUDA. All models inference-only; no fine-tuning in the core study. The total TTS call budget (n segments × languages × max regenerations) is estimated from E0 RTF before E4 is sized. |
| Storage | ≈10 GB compressed / ≈20 GB working for the datasets; model weights estimated at 15–30 GB. 526 GB free. |
| Missing tooling | ffmpeg and Docker not installed; Python is the system 3.9.6 (a uv-managed 3.11/3.12 env is needed). |
| Access the owner must obtain | HF account + accepted gates (pyannote, AI4Bharat, CometKiwi/xCOMET); Mozilla Data Collective account (optional); written licence clarification from AI4Bharat for IndicVoices-R (optional); human raters + consent + ethics approval if required. |
| Solo-developer scope | The research method (Phase 12) and its experiments are the critical path. App modules not needed by the experiments (mastering, multitrack editing, distribution) should be built after E1 passes. |

## 8. Ethics and licence notes
- Voice prompts come from consented read-speech corpora (LibriTTS-R; FLEURS speakers in the dubbing scenario). Generated audio is research output, is not presented as real, and is not redistributed beyond what the licences permit.
- XTTS-v2 outputs are themselves NC-restricted (CPML), so they are research use only.
- No user or personal audio is sent to external APIs.

## 9. Go / no-go verdict

### **CONDITIONAL GO**: proceed with Direction A′ (research_gap.md §5)

Justification:
- (a) A defensible, specific gap survived an adversarial search (G1 + G2 + G5, with G7 as preliminary evidence).
- (b) Ground truth for the central claim can be built from real gold references (FLEURS) by oracle substitution, without fabrication.
- (c) Everything is inference-only and sized for the laptop.

**Gates that turn this into NO-GO or a pivot**:

| Gate | Pass condition (pre-declared) | If it fails |
|---|---|---|
| G-1 TTS feasibility (E0) | At least one speaker-conditioned TTS covering ≥2 of {hi, fr, de, es} runs locally, with measured RTF making the E4 budget fit in ≤ ~72 h total compute | Reduce languages/segments, or pivot to monolingual long-form (narrower claim) |
| G-2 Defect census (E1) | ≥100 defective segments on FLEURS dev under B0, with ≥2 stages each contributing ≥15% of defects | If defects are too rare, there is no room for selective correction. Report the census as a finding and pivot to G7, the detector-validity study. |
| G-3 Novelty re-check | Repeated search (plus a citation crawl from Vox-Evaluator, AuDirector, LACI and Farinhas 2025) finds no paper doing G1+G2 | Re-scope the claim around whatever remains |
| G-4 Human evaluation | Owner confirms raters and consent process | Restrict claims to automatic metrics and state this as a limitation; no naturalness claims |

### Next steps (Phase 0b, then Phase 1)
1. Environment: uv Python 3.11/3.12 env, ffmpeg (via Homebrew), pinned dependencies.
2. Acquisition scripts with SHA-256 manifests for FLEURS (5 test + dev configs) and LibriSpeech-Long, plus audio decode validation.
3. E0 model pilot, then the E1 defect census, then gate decisions recorded in `RESEARCH_LOG.md`.
4. In parallel: Phase 1 requirements specification for the application.
