# OMNICAST — Research Gap Analysis (Phase 0)

Date: 2026-11-07. Evidence base: [`literature_review.csv`](literature_review.csv) (119 verified papers) and the per-stream overlap assessments in [`literature_review/raw/`](literature_review/raw/).

Every "Potential gap" below means **our searches found no prior work**. It does not mean prior work has been proven absent. Each gap must be re-checked before submission, because 2026 venues are still being indexed.

## 1. Verdict on the original hypothesis

The master brief proposed: *"Quality-Aware Adaptive Orchestration — identify, localise and selectively correct defective segments, verify, and reduce regeneration cost."*

**As originally stated, this is NOT novel.** Each core element already exists:

| Element of the original hypothesis | Existing work (verified) | Status |
|---|---|---|
| Score generated TTS with ASR round-trip + speaker similarity; regenerate / pick best | Llasa (arXiv 2025); Yu & Kang (ICML-W 2026); "Refinement Buys Intelligibility…" (NeurIPS-W 2026) | **Confirmed overlap** |
| Localise defective span → regenerate only it → re-verify | Vox-Evaluator (AAAI 2026); LACI "Taming Long-form TTS" (arXiv Sep 2026) | **Confirmed overlap** |
| Critic-triggered per-segment regeneration in a long-form audio pipeline with human refinement | AuDirector (Interspeech 2026) | **Partial overlap** (no translation; single action type) |
| Multi-evaluator reranking in dubbing | HW-TSC, IWSLT 2024 (LSE-D + CER) | **Partial overlap** (two signals; all candidates generated; no budget) |
| QE-gated selective correction / compute-aware deferral | Fernandes et al. NAACL 2022; Farinhas et al. EMNLP 2025; Farooq & Kanojia arXiv 2026 | **Partial overlap** (text MT; MT-only stage in S2ST) |
| Cross-segment consistency (speaker / prosody) in long-form TTS | MagpieTTS-LF (Interspeech 2026); Context-Aware Memory (Interspeech 2025); LFSBench (Findings ACL 2026) | **Confirmed overlap** for monolingual TTS |

A reviewer would rightly call "detect bad segments and regenerate them" incremental over Vox-Evaluator, LACI and AuDirector.

## 2. Novelty overlap table: refined sub-claims

| # | Sub-claim | Closest prior work | Status | What remains undone |
|---|---|---|---|---|
| G1 | Per-segment choice among **heterogeneous, cross-stage** corrective actions (accept / regen-TTS / retranslate / rechunk / realign / human), driven by multi-evaluator evidence | AuDirector (1 action); HW-TSC 2024 (select candidate); Padmanabhan WMT25 (retranslate vs post-edit, text only); Mathur et al. 2026 (search vs refine buy different dimensions) | **Potential gap** | A policy over a multi-stage action space in a speech-generation pipeline |
| G2 | **Stage-level error attribution** (ASR vs MT vs segmentation vs TTS) feeding action choice | Le et al. 2016 and Dou et al. 2025 (ASR vs MT only) | **Partial overlap** (2 stages, text output) | Attribution across 3–4 stages for *synthesised* translated speech, with attribution labels validated against references |
| G3 | **Calibrated-uncertainty deferral** of speech segments to human review | Kuan et al. 2026 (audio-LLM UQ benchmark, deferral as open application); Uncertainty-aware MOS / COMET (evaluators only) | **Potential gap** | Deferral policy with measured human-effort vs quality trade-off |
| G4 | **Multi-dimensional post-correction verification**, including neighbour-seam continuity | Vox-Evaluator (re-evaluates one utterance); LACI (wSIM) | **Partial overlap** | Verification that a repair does not break continuity with both neighbours in translated long-form output |
| G5 | **Quality-vs-compute frontier** for selective vs full regeneration vs uniform best-of-N in a translation-to-speech pipeline | Snell et al. ICLR 2025 (LLMs); Farinhas 2025 (MT); Llasa (uniform scaling) | **Partial overlap** | Pareto curves for long-form multilingual speech production. LACI and Vox-Evaluator report no cost and no full-regeneration baseline. |
| G6 | **Cross-lingual, timing-constrained continuity** in long-form dubbed speech | Monolingual long-form TTS work (§1). The S2ST benchmark (Findings EMNLP 2026) reportedly lists long-form drift as uncaptured. | **Potential gap** | Measuring and controlling drift when every segment is translated and duration-constrained |
| G7 | **Segment-level validity of QC detectors on non-English synthesised translated speech** | TTSDS2, VMC2023, S2ST benchmark (show MOS predictors fail); Carbonneau et al. (language out of scope for SIM) | **Potential gap** (evaluation study) | Measured detection precision/recall of each detector against reference-derived and human labels, per language |
| G8 | Choosing segmentation granularity / budget allocation alone (Direction C standalone) | Snell; Farinhas; Tomani 2024; Won 2025 | **Partial overlap**; weak standalone | Not recommended as the primary claim |

## 3. Existing-system comparison

✓ = feature present, ✗ = feature absent, ~ = partial. Absence means "not described in the paper".

| System | Translation | Long-form | # evaluator types | Action types | Uncertainty | Verifies fix | Seam continuity | Compute reported | Human-in-loop |
|---|---|---|---|---|---|---|---|---|---|
| Llasa (2025) | ✗ | ✗ | 2–3 | 1 (select) | ✗ | ✗ | ✗ | ~ (scaling curves) | ✗ |
| Vox-Evaluator (AAAI 2026) | ✗ | ✗ | 1 (multi-level) | 1 (inpaint) | ✗ | ✓ | ✗ | ✗ | ✗ |
| LACI (arXiv 2026) | ✗ | ✓ | 1 (attention) | 1 (rollback) | ✗ | ~ | ~ (wSIM metric) | claims negligible, not measured | ✗ |
| AuDirector (Interspeech 2026) | ✗ | ✓ | 1 (critic) | 1 (regen) | ✗ | ~ | ✗ | ✗ | ✓ |
| HW-TSC (IWSLT 2024) | ✓ | ✗ | 2 (LSE-D, CER) | 1 (select) | ✗ | ~ | ✗ | ✗ | ✗ |
| Won et al. (EMNLP 2025 demo) | ✓ | ✗ | 2 (length, COMET) | 1 (rewrite) | ✗ | ~ | ✗ | qualitative | ✓ |
| Farooq & Kanojia (arXiv 2026) | ✓ | ✗ | 1 (QE) | 1 (MT correct) | ~ (threshold) | ✗ | ✗ | ✓ | ✗ |
| Farinhas et al. (EMNLP 2025), text MT | ✓ | ✗ | 1 (QE) | 1 (defer) | ~ | ✗ | n/a | ✓ | ✗ |
| **OMNICAST (proposed, not yet built)** | ✓ | ✓ | ≥5 | 5–6 | ✓ | ✓ | ✓ | ✓ | ✓ |

The OMNICAST row is a design target. Every cell in it is **NOT YET EVALUATED**.

## 4. Three ranked novelty directions

Scored 1 (poor) to 5 (good). The scores are the lead researcher's judgement from the evidence above, not measurements.

| Criterion | **A′ Attribution-driven heterogeneous correction under budget** | **B′ Cross-lingual timing-constrained continuity** | **C Budgeted regeneration alone** |
|---|---|---|---|
| Research overlap (5 = least) | 3: components exist; the combination and attribution do not | 4: monolingual done, cross-lingual not found | 2: strong MT/LLM precedent |
| Technical originality | 4 | 3 | 2 |
| Solo feasibility | 3: many components, but all inference-only | 2: needs long-form multilingual data with references, which is scarce | 4 |
| Real-data availability | 4: FLEURS gives gold transcripts and gold translations (n-way parallel) | 2: no verified long-form multilingual corpus with references | 4 |
| Measurability | 4: oracle substitution gives ground-truth attribution (see PHASE0_VERDICT §5) | 3: continuity metrics are proxies; needs human rating | 4 |
| Compute (M3 Pro, 18 GB) | 3: many TTS calls; sized subsets | 3 | 4 |
| Reproducibility | 4 | 3 | 4 |
| Publication suitability | 4: Interspeech / ICASSP / ACL-Findings-style | 3 | 2 |
| **Total** | **29** | **23** | **26** |

**Recommended primary contribution: A′.** B′ supplies first-class signals (seam continuity, cumulative timing) to A′ and is an ablation axis. C becomes A′'s *evaluation axis*, reporting quality-vs-compute. G7, the detector validity study, is a necessary **preliminary result** inside the same paper, not a separate claim. A′ narrowly beats C on totals; it is preferred because C alone is the weakest on originality and publishability.

## 5. Precise statement of the candidate contribution

> For long-form speech produced by an ASR → MT → TTS cascade, we propose an attribution-driven correction policy. For each segment it (i) infers which pipeline stage most likely caused a detected defect, using multi-detector evidence; (ii) selects among heterogeneous corrective actions, or defers to a human, using calibrated uncertainty and the expected cost of each action under a global compute budget; and (iii) accepts a correction only if it passes multi-dimensional verification, including continuity with neighbouring segments. Stage attribution is validated against ground truth built from **oracle substitution** of gold transcripts and gold reference translations. We report quality–compute frontiers against a fixed pipeline, uniform best-of-N, full regeneration and single-action repair, with selection and evaluation done by disjoint model families.

Things to claim only if experiments support them: improvement on any specific metric, cost savings, generalisation across languages. All are **NOT YET EVALUATED**.

## 6. Risks to the novelty claim
1. A 2026 paper we did not find already does G1/G2. **Mitigation:** re-run searches before writing, and add a citation-graph crawl from Vox-Evaluator, AuDirector, LACI and Farinhas 2025.
2. Natural defect rates in a modern cascade may be too low for selective correction to matter. **Mitigation:** measure the defect rate in the Phase-0b pilot before building the policy (go/no-go gate, PHASE0_VERDICT §9).
3. The policy may not beat the strong simple baseline "uniform best-of-N with an ASR verifier". This is a valid **negative result** and will be reported as such.
