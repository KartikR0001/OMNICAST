# Stream 1: Long-form speech generation, long-form TTS, cross-segment coherence

Review date: 2026-11-07. Companion table: `stream1_longform.csv` (25 papers, all VERIFIED by opening the arXiv / ACL Anthology / ISCA / NeurIPS / PMLR page; venue and DOI checks for ICASSP/AAAI/TASLP papers went through OpenAlex because IEEE Xplore and the AAAI OJS page were bot-blocked).

Overlap labels in the CSV are relative to OMNICAST's candidate contribution (multi-evaluator, uncertainty-aware, per-segment corrective-action policy with verification and a quality-vs-compute comparison). "No supporting evidence" means the paper gives no evidence that it already does what OMNICAST proposes. It does not mean the paper is irrelevant.

## 1. What is solved (or close to it)

**Single-pass long-form generation is now possible.**
- SpeechSSM (Park et al., ICML 2025) does textless continuation for up to about 16 min in bounded memory.
- VibeVoice (2025) claims up to 90 min across 4 speakers.
- MoonCast (NeurIPS 2025) generates long-context podcasts.
- Qwen3-TTS (2026) claims more than 10 min with long-form WER around 1.2-1.5%.

These systems remove the need for segmentation in English and Chinese. That weakens any OMNICAST claim that segment-wise generation is required for length alone.

**Cross-sentence context for prosody is a mature line of work.**
- Text context: Xu et al. ICASSP 2021; CUC-VAE (ACL 2022).
- Acoustic context: Oplustil-Gallegos et al. SSW 2021; Xin et al. 2022.
- Paragraph models: ParaTTS (TASLP 2022); ContextSpeech (Interspeech 2023).
- Style continuity: Lei et al. ICASSP 2023.
- Memory: CAM (Interspeech 2025).

All of these show that conditioning on the previous segment's text or speech improves coherence when synthesizing sentence by sentence.

**Inference-time cross-chunk continuity in chunked TTS has been done.**
- MagpieTTS-LF (Interspeech 2026) carries text tokens, encoder state and the attention prior across sentence chunks. It defines a Prosodic Boundary Discontinuity metric (dF0 and dEnergy within ±1 s of boundaries) and plots speaker similarity and UTMOSv2 against position.
- Prosodic Boundary-Aware Streaming (2026 preprint) uses bounded sliding-window context: long-form WER falls from 71.0% to 4.8%.
- Speaking Longer Than Learned (2026 preprint) applies training-free attention fixes to VoXtream2.

**Long-form consistency evaluation exists.**
- LibriSpeech-Long and quality-over-time metrics (SC-LL, N-MOS-T) from SpeechSSM.
- LFSBench (ACL Findings 2026): windowed timbre consistency, reverb consistency, a learned prosodic-coherence judge, and 17 scenarios.
- wSIM, a worst-window speaker similarity (Taming Long-form TTS, 2026).
- Speaker-drift detection with segment cosine similarity plus an LLM judge (ICASSP 2026).
- Clark et al. (SSW 2019): sentence-level ratings do not agree with paragraph-level ratings.

**Detect, localize and regenerate exists at two granularities.**
- Vox-Evaluator (AAAI 2026) works at sentence level. It localizes error spans (predicted words DTW-aligned to the text, plus a quality head), masks them, and re-synthesizes with an editing TTS, then re-evaluates over 2 iterations. Seed-TTS test-en WER for F5-TTS falls from 1.73 to 1.42, and its failure rate from 14% to 6%.
- LACI / Taming Long-form TTS (2026 preprint) works on long-form generation. It monitors attention, rolls back to the failure onset and regenerates under a temporary constraint. Worst-of-10 WER on prompts over 1,500 words falls from 35.2% to 3.4%, and catastrophic generations from 26% to under 1%.

## 2. What is not solved: open problems the authors themselves state

- **Long-form quality still trails human speech.**
  - SpeechSSM reports zero side-by-side wins against ground truth.
  - CAM reports "a noticeable gap" to real audiobooks.
  - LFSBench finds models lag real speech on prosodic coherence and expressiveness. Richness is 3.42 vs 4.35 and hierarchy 3.01 vs 3.94 for closed-source single-speaker systems.
- **Language coverage is narrow.**
  - LFSBench covers only Chinese and English.
  - VibeVoice supports English and Chinese only.
  - CosyVoice 2 degrades on Japanese and Korean.
  - Seed-TTS reports reduced prosodic variation in long-form output.
  - Balalaika-Longform (2026 preprint) shows open models collapse on 1,200-word Russian text. CosyVoice3 WER is 99.9% with short-window fine-tuning, and F5-TTS stays above 90%.
- **Evaluation gaps.**
  - SpeechSSM's speaker similarity is an aggregate only.
  - Qwen3-TTS evaluates long-form with mean WER only.
  - The SpeechSSM authors note that ASR-based metrics miss silences and non-speech.
  - LFSBench says its semantic and emotional transition analysis is preliminary.
- **Recovery limits.** LACI cannot rescue VoxCPM2 beyond 1,300 words; the authors call this a model coherence limit. LACI also does not quantify wall-clock overhead. Vox-Evaluator claims correction is cheaper than full regeneration but gives no cost numbers.

## 3. Novelty overlap assessment

### Direction A: quality-aware adaptive orchestration

**Already done (partial overlap):**
- **Selective regeneration of flagged spans, then re-verification.** Vox-Evaluator does this at sentence level, for TTS errors only. LACI does it for long-form TTS with rollback, using an attention signal and a single action. Both report large error reductions, so OMNICAST cannot claim that "selective regeneration after automatic detection" is new.
- **Localized quality and error evaluators.** Vox-Evaluator, Kuhlmann et al. (ICASSP 2026) for frame-level quality, and Huang et al. (ICASSP 2026) for speaker drift. These could serve as OMNICAST evaluator components.

**Not found in this stream:**
- A policy that fuses several heterogeneous evaluators: ASR round-trip, translation QE, speaker similarity, boundary continuity, timing and acoustic quality.
- Uncertainty estimates that drive the choice among different action types: accept, re-TTS, retranslate, rechunk, realign or human review. Both existing systems have one action, regenerate.
- A comparison against fixed pipelines and full regeneration on a quality-vs-compute curve. LACI has no chunking or best-of-N baseline and does not quantify overhead. Vox-Evaluator has no best-of-N or reranking baseline and no cost numbers.

I did not check translation, dubbing or S2ST orchestration (other streams). This is a gap only within long-form TTS work.

### Direction B: cross-segment consistency preservation

**Largely done for monolingual TTS:**
- **Confirmed overlap:** MagpieTTS-LF and CAM.
- **Partial overlap:** ParaTTS, ContextSpeech, Lei 2023, Xin 2022, Xu 2021, CUC-VAE, the Prosodic Boundary-Aware Streaming paper, Speaking Longer Than Learned, and the single-pass systems.
- **Metrics:** LFSBench timbre consistency, MagpieTTS-LF PBD and wSIM already exist.

**Not found here:**
- Consistency preservation when segments come from translation, with a different language from the source and duration constraints from timing alignment.
- Preserving the source speaker's prosody contour across translated segments.
- Repair of one segment that keeps both neighbouring seams consistent. Vox-Evaluator inpainting conditions on surrounding speech, but only inside one utterance.

The defensible part of B is therefore narrow: cross-lingual, timing-constrained continuity.

### Direction C: resource-aware adaptive generation

**Done:**
- Efficiency for long-form generation: SpeechSSM (>120x throughput), ContextSpeech (linearized attention), CAM (64 memory tokens vs about 900).
- Chunk and streaming trade-offs: CosyVoice 2 streaming vs offline; the Prosodic Boundary-Aware Streaming paper with bounded context.
- LACI claims negligible overhead.

**Not found:** any work in this stream that chooses segmentation granularity or a regeneration budget per segment under an explicit compute budget, or that reports a quality-vs-compute Pareto curve for long-form TTS. A general web search for TTS-specific adaptive test-time compute found only LLM-reasoning papers and one audio super-resolution paper (arXiv 2508.02391, not verified in depth).

## 4. Search queries run

Main searches:
- LFSBench long-form speech benchmark
- long-form text-to-speech prosody consistency across sentences chunk boundary arXiv 2025
- speaker drift long-form TTS evaluation speaker similarity over time
- VibeVoice technical report long-form multi-speaker 90 minutes arXiv
- MoonCast high-quality zero-shot podcast generation long-context arXiv
- MoonCast podcast generation NeurIPS 2025 openreview
- cross-utterance context prosody TTS "cross-utterance" BERT embeddings speech synthesis
- ContextSpeech expressive and efficient text-to-speech for paragraph reading Interspeech 2023
- TTS segment-level automatic quality check regenerate failed segments ASR verification long-form audiobook generation
- audiobook speech synthesis acoustic and textual context multi-sentence coherent prosody 2022 arXiv
- Qwen3-TTS technical report long-form generation minutes
- Oplustil-Gallegos "previous acoustic context" TTS Interspeech 2021
- spoken language model long-form speech continuation minutes 2025 2026 coherence follow-up SpeechSSM
- "LibriSpeech-Long" benchmark long-form speech language model 2026
- compute budget adaptive regeneration text-to-speech best-of-N selective resampling verifier inference-time scaling TTS
- cross-segment consistency speaker prosody consecutive segments speech-to-speech translation dubbing long-form context
- long-form TTS chunk boundary repair re-synthesis inpainting seam consistency segment-level regeneration speech editing
- uncertainty estimation text-to-speech output confidence segment-level reject regenerate

I also ran venue and DOI confirmation searches (ISCA archive, ACL Anthology, OpenAlex). Forward citations of SpeechSSM and LibriSpeech-Long were searched, but no 2026 paper reporting on LibriSpeech-Long surfaced. This is a limitation of the search, not evidence that none exist.

## 5. Notes, exclusions and caveats

- **LFSBench naming.** The ACL Anthology abstract (Findings ACL 2026, DOI 10.18653/v1/2026.findings-acl.112) names the benchmark LFSBench. arXiv 2605.28618 v1 calls it SwanBench-Speech in its abstract and body, with LFS-Bench in some captions. It is the same paper by the same 15 authors.
- **F5-TTS.** The paper documents no long-text handling. Repository-level chunked inference was not verified, so it is not claimed.
- **Seed-TTS.** It documents no long-form handling and only notes reduced long-form prosodic variation as a limitation.
- **MaskGCT.** Not checked for long-form handling, so it is not included.
- **Excluded after checking.** Each was verified but judged marginal or outside scope:
  - Shim et al., Interspeech 2025: prosodic phrase boundaries with punctuation, within sentence.
  - DiTAR+ (arXiv 2609.13909): only 25-35 s utterances.
  - Stable AR low-frame-rate tokens (arXiv 2607.29363): no long-form numbers in the abstract.
- **Not verified, not included.** MOSS-TTS (arXiv 2603.18090; verified title only, no long-form numbers in the abstract), HIGNN-TTS (ASRU 2023; seen only in OpenAlex), and MMCE-Qformer / CLAP-RAG (baselines named in CAM).
- **Discrepancies inside source papers.**
  - MagpieTTS-LF: MLS vs HiFiTTS test-set description.
  - Qwen3-TTS: the long-form WER values in the text differ from the table.
  - Vox-Evaluator: the failure-rate baseline is 12% in the text vs 14% in the table.
  - The CSV records the table values.
