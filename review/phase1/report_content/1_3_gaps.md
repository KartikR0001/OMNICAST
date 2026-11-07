# 1.3 Research Gap and Phase-1 / Phase-2 Scope

> **Correction (audit F-05, 2026-11-07).** The earlier draft (kept below, struck) claimed that Phase-1 "closes"
> literature gaps. That contradicted the project's own Phase-0 analysis (research/research_gap.md §1), which
> found the detect → regenerate → verify loop already published. Current statement:

Phase-1 implements a rule-based detect → verify → repair baseline. This loop overlaps published work
(Vox-Evaluator, AuDirector, LACI — per PHASE0_VERDICT.md and research/research_gap.md §1). The open gap, A′
(budget-constrained, stage-attributed choice among heterogeneous corrective actions, validated by oracle stage
substitution), is Phase-2 work, and must first survive an adversarial literature re-check (gate G-3).

---

<details><summary>Superseded draft (not used in the report)</summary>

# 1.3 Identified Research Gaps and Phase-1 / Phase-2 Scope

Synthesizing the 123 surveyed papers and the 4 supervisor-provided papers reveals three concrete gaps at the intersection of long-form automatic dubbing and inference-time quality assurance:

| Gap ID | Literature Limitation | Evidence from Surveyed Papers | How OMNICAST Addresses the Gap |
|---|---|---|---|
| **Gap G1: Open-Loop Cascaded Dubbing** | Classical automatic dubbing cascades (`ASR → MT → TTS → Mix`) execute in a single feed-forward pass. When a segment suffers TTS mispronunciation, duration overrun, or clipping, the defective audio is stitched directly into the master output. | Federico et al. (IWSLT 2020), Lakew et al. (ICASSP 2022), ZeST (2024), and LongSpeech (2026) perform zero post-synthesis audio verification or selective repair. | **Phase-1 (Built & Verified):** OMNICAST Module-2 evaluates every synthesized segment across four orthogonal detectors (`D1` held-out CTC CER, `D2` duration ratio, `D3` clipping/silence/empty audio, `D4` translation check) before timeline reconstruction. |
| **Gap G2: Self-Confirming Evaluator Bias** | Prior TTS self-correction pipelines often reuse the same ASR family (`Whisper`) for both transcription and TTS round-trip evaluation, which masks silence hallucinations and shared lexical biases. | Koenecke et al. (FAccT 2024) and Barański et al. (ICASSP 2025) document systematic Whisper hallucinations on non-speech/silence; Bain et al. (WhisperX, 2023) show CTC models provide stricter character/phoneme alignment. | **Phase-1 (Built & Verified):** OMNICAST pairs an encoder-decoder in-loop ASR (`Whisper-large-v3-turbo` on MLX) with a distinct wav2vec 2.0 CTC held-out evaluator (`facebook/mms-1b-all`), eliminating shared-decoder confirmation bias. |
| **Gap G3: Unverified Single-Stage Regeneration vs. Multi-Stage Attribution** | Recent inference-time repair works either only re-synthesize TTS (`Vox-Evaluator`, AAAI 2026; `LACI`, 2026) or only re-translate MT (`Farooq & Kanojia`, 2026), and rarely verify whether a candidate repair actually improved the segment before overwriting. | In `Farooq & Kanojia (2026)`, unverified constrained beam correction degraded BLEU; in `Vox-Evaluator (2026)`, only monolingual TTS inpainting is considered. | **Phase-1 (Rule-Based Policy v0):** Implements verified selective repair (`REGENERATE_TTS`, `RETRANSLATE`, `HUMAN_REVIEW`) with strict non-regression rollback and immutable audio versioning (`v1`, `v2`, `v3`).<br>**Phase-2 (Research Direction A′):** Extends Policy v0 into a learned stage-attribution and budget-constrained knapsack repair policy validated via oracle stage substitution. |


</details>
