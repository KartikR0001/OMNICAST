# Related Work (draft for the paper)

Draft status: Phase 0, 2026-11-07. Every cited work is a VERIFIED row in [`literature_review.csv`](literature_review.csv); full bibliographic data and links are there. Numbers quoted here were read on the paper page. Those also independently re-checked by the lead researcher are marked †. Before submission, convert to BibTeX and re-verify every venue.

## Long-form speech generation

Long-form speech generation has moved from cross-sentence prosody modelling to multi-minute generation:
- **Cross-sentence prosody modelling**: cross-utterance BERT embeddings (ICASSP 2021), CUC-VAE (ACL 2022), ParaTTS (IEEE/ACM TASLP 2022) and ContextSpeech (Interspeech 2023).
- **Multi-minute generation**: SpeechSSM (Park et al., ICML 2025) introduced LibriSpeech-Long for evaluating multi-minute outputs. LFSBench (Pan et al., Findings ACL 2026)† covers 1,101 samples across 17 scenarios with seven automated metrics, including windowed timbre consistency.
- **Inference-time long-form methods**: MagpieTTS-LF (Interspeech 2026) and Context-Aware Memory (Interspeech 2025) carry context across chunks and measure boundary prosody and speaker drift.
- **Failure modes**: long-form autoregressive TTS skips, repeats and collapses. LACI (Wang et al., arXiv 2026)† detects these online and rolls back, reducing worst-of-10 WER on >1,500-word prompts from 35.2% to 3.4%.

This work is monolingual. None of it addresses segments that are themselves translations with duration constraints.

## Automatic dubbing and speech translation

Automatic dubbing work concentrates on isochrony:
- **Prosodic alignment**: Federico et al. (IWSLT 2020) and later Interspeech work.
- **Length-controlled MT**: isometric MT (Lakew et al., ICASSP 2022), the IWSLT 2022 isometric task, and VideoDubber (AAAI 2023).
- **Preference optimisation for duration**: SSPO (ACL 2025).
- **Shared tasks**: the IWSLT 2023 and 2024 dubbing tracks.

Some systems already use generate-then-select:
- HW-TSC's IWSLT 2024 system† reranks variable-length outputs by lip-sync error and CER.
- Won et al. (EMNLP 2025 demo) iterate an LLM rewrite to a phoneme budget, avoiding repeated synthesis.
- DoCIA (Findings ACL 2025) adds document context to speech translation with an accept/reject refinement gate.

Direct and expressive S2ST (Translatotron 2/3, SeamlessM4T, Seamless, TransVIP) is complementary: it removes cascade stages rather than orchestrating them.

Koudounas et al. (Findings EMNLP 2026)† benchmark S2ST across 46 metrics in eight dimensions. Their benchmark operates on FLEURS and CVSS sentence-level data and does not cover long-form drift. Throughout this area, evaluation is sentence- or clip-level.

## Quality evaluation of synthesised and translated speech

**MOS predictors.** Reference-free MOS predictors are commonly used as proxies for naturalness: MOSNet, NISQA, DNSMOS, UTMOS and the VoiceMOS Challenge systems. Their utterance-level reliability is limited:
- TTSDS2 (arXiv 2025)† reports Spearman correlations with human MOS between −0.12 and 0.51 for UTMOS, and −0.32 and 0.05 for NISQA, across four conditions.
- The VoiceMOS 2023 French track shows degraded zero-shot transfer.

**ASR round-trip WER.** Widely used, but has known biases:
- Normalisation effects in multilingual evaluation (EMNLP 2024).
- Whisper hallucination on non-speech audio (FAccT 2024; ICASSP 2025).
- Selector/evaluator family alignment that inflates best-of-N gains (Yu & Kang, ICML 2026 workshop).

**Speaker similarity.** Measured with embeddings such as ECAPA-TDNN, but known to be confounded by segment length and channel (Interspeech 2022; SSW 2025).

**Translation quality.**
- Reference-based: COMET.
- Reference-free QE: CometKiwi.
- Error-span detection: xCOMET.
- Speech-input QE: SpeechQE, BLASER 2.0.
- Uncertainty-aware variants exist for COMET (Findings EMNLP 2021) and MOS prediction (Interspeech 2024).

## Verifier-guided regeneration and selective correction

**Speech.**
- Inference-time scaling with ASR and speaker-similarity verifiers is established for TTS (Llasa, 2025). Different verifiers buy different quality dimensions (NeurIPS 2026 workshop).
- Localised repair is published: Vox-Evaluator (AAAI 2026)† detects erroneous spans, masks them, regenerates them with a speech-editing back-end such as VoiceCraft (ACL 2024), and re-evaluates.
- AuDirector (Interspeech 2026)† embeds critic-triggered regeneration and human refinement in a multi-agent long-form audio storytelling system.

**Text MT.**
- Quality-aware decoding (NAACL 2022) and quality-aware translation models (ACL 2024).
- Refinement methods: LLMRefine, TEaR.
- The WMT25 QE-informed correction task.
- Quality-aware deferral to a larger model, which reduces large-model calls (Farinhas et al., EMNLP 2025).

**Inside S2ST.** Farooq & Kanojia (arXiv 2026) apply a QE gate, correcting the MT stage only.

**Error attribution.** Attribution across cascade stages has only been studied for ASR vs MT (Le et al. 2016; Dou et al. 2025).

## Positioning

Prior systems each use one corrective action in one stage: regenerate TTS, inpaint, select a candidate, or retranslate. None reports a quality–compute frontier against full regeneration in a translation-to-speech pipeline, and none attributes defects across ASR, MT, segmentation and TTS. OMNICAST's candidate contribution is the *cross-stage action-selection policy*, with attribution validated against reference-derived ground truth, and its evaluation on quality–compute frontiers. It does not claim novelty for detection, selective regeneration or any individual evaluator, all of which it reuses.
