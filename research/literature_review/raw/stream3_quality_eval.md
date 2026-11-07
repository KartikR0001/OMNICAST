# Stream 3: Audio/speech quality evaluation and automatic QC

Compiled 2026-11-07. 38 papers. All 38 are VERIFIED: I opened the arXiv record (export.arxiv.org API or the abs/html page), and for most I also checked the ACL Anthology, ISCA archive, or Crossref DOI record. None are UNVERIFIED. The CSV is `stream3_quality_eval.csv` in this folder.

How verification and extraction worked:
- Metadata (title, authors, year, venue, DOI) comes from arXiv, ACL Anthology, ISCA archive, Crossref or neurips.cc. When a venue is known only from the arXiv comment, the CSV says "per arXiv comment".
- The "results" field holds only numbers I read in the abstract or the full-text HTML. Anything else says "see paper (not extracted)".
- Published titles differ from the arXiv titles for two papers. Both versions are recorded in the CSV:
  - Vox-Evaluator was published at AAAI-26 as "Enhancing Stability and Fidelity for Zero-Shot TTS with a Multi-Level Evaluator".
  - Audiobox Aesthetics was published at ASRU 2025 as "...Unified Automatic Assessment for Speech, Music and Sound".
- Leads I dropped or merged:
  - "SpeechMOS" appears to be a GitHub packaging of UTMOS, not a paper. I found no paper and did not include it.
  - WavLM-SV is covered through the Carbonneau et al. and LACI rows rather than getting a separate row.

## Narrative notes

### 1. MOS predictors (MOSNet, NISQA, DNSMOS, UTMOS, UTMOSv2, Squim, Audiobox Aesthetics)
- **Utterance-level reliability is much worse than system-level reliability.** MOSNet (2019) already said this. In VMC2022 the best utterance-level SRCC was about 0.90, but that was on a wide-quality 2008–2020 pool. On today's near-human TTS ("zoomed-in" VMC2024 Track 1), the winning UTMOSv2 reaches only **utterance SRCC 0.58–0.61**, against system SRCC 0.85–0.92. OMNICAST works in exactly this regime: it makes per-segment decisions over outputs of similar quality.
- **Out-of-domain and non-English results are fragile.** In VMC2023 French TTS, both the SSL-MOS and UTMOS baselines had system SRCC **<0.35** on the Spoke sub-track. No team was consistent across tracks, and the organisers state that general-purpose MOS prediction "remains unsolved".
- **Independent re-validations are discouraging:**
  - TTSDS2 (English, 4 domains) found these Spearman correlations with MOS: UTMOS −0.12 to 0.51, UTMOSv2 0.05 to 0.39, NISQA −0.32 to 0.05, DNSMOS 0.31 to 0.57. SQUIM-MOS did best at 0.48 to 0.68.
  - COMPASS (S2ST, 10 languages, human study in dubbing, podcast and medical domains) found UTMOS and NISQA-MOS **near-zero or negative** against listener preference, e.g. NISQA vs emotion preservation in dubbing ρ = −0.90.
- **Uncertainty-aware MOS** (Wang et al., Interspeech 2024) shows that heteroscedastic regression plus MC-dropout supports selective prediction and OOD detection. This is the right mechanism for the "abstain / escalate to human" branch, but it is not validated multilingually.
- **Practical use in OMNICAST:**
  - Use DNSMOS P.835 (SIG/BAK/OVRL) and Squim objective estimates as *defect detectors*: noise, clipping, bandwidth problems, gross artifacts.
  - Do not use them as naturalness rankers.
  - Use UTMOS-family scores only as a weak, English-biased feature, and preferably relative to a per-voice baseline.

### 2. Speaker similarity
- ECAPA-TDNN and WavLM-SV cosine similarity is the de-facto SIM metric.
- Deja et al. 2022 show that a learned mapping from embeddings to MUSHRA reaches Pearson 0.78 per utterance, which is better than raw cosine.
- Carbonneau et al. (SSW13 2025) show three confounds that shift scores independent of identity: **duration** (same-speaker short-vs-long split gives EER 0.30–0.39 instead of ~0.5), **noise**, and **equalization**. Embeddings also ignore rhythm.
- **Language and emotion were not tested.** That is exactly the cross-lingual dubbing case: the same voice speaking a different language. This is an evidence gap. Cross-lingual SIM thresholds must be calibrated empirically per language pair.
- LACI ("Taming Long-form TTS", 2026) shows that utterance-level SIM hides mid-stream identity switches. Their windowed wSIM (8 s windows, 4 s stride) exposed worst-case SIM of 0.01. Use windowed SIM within long segments.

### 3. Intelligibility via ASR round-trip
Known pitfalls, all evidenced:
1. **ASR-family coupling.** Yu & Kang (ICML-W 2026) show that Best-of-N verifier gains depend on which ASR family evaluates. If the same ASR both selects and scores, the gains are inflated. OMNICAST should report WER with a held-out ASR family.
2. **Normalization.** Manohar et al. (EMNLP 2024) show that Whisper/MMS normalizers artificially improve WER for Indic scripts. Use language-aware normalization or CER.
3. **ASR hallucination on silence and non-speech.** Koenecke et al. (FAccT 2024) found ~1% of transcriptions contain whole hallucinated phrases, linked to non-vocal stretches. Barański et al. (ICASSP 2025) catalogue frequent Whisper hallucinations on non-speech and propose a bag-of-hallucinations filter. VAD gating is required before the round-trip.
4. **ASR overconfidence.** Huo et al. (ASRU 2025) found 10–20% of Whisper tokens are wrong with confidence >0.7 at low SNR. Raw token probabilities are not calibrated.
5. **WER does not equal comprehension.** SP-MCQA shows that low WER can coexist with wrong key information such as numbers and names. Add entity- and number-specific checks.

### 4. TTS hallucination detection and localization
- LM-based TTS hallucinations (repetition, skipping, misalignment) correlate with model uncertainty (GOAT, EMNLP 2025). Alignment-head attention can detect them in near real time (LACI).
- Vox-Evaluator (AAAI 2026) localizes error spans (IOU 0.782) and inpaints only those spans, which cut WER by about 16–32% relative (computed from its Table 3). Its evaluator's utterance-level quality PCC is only 0.541.
- These methods are English-only and need white-box access to the TTS.

### 5. MT quality estimation and speech-translation QE
- **CometKiwi** is reference-free and is the natural "retranslate" trigger.
- **xCOMET** adds error spans (minor/major/critical) and has a reference-free mode. Hallucination AUROC is about 0.89–0.90, but average error-span F1 is only about 0.27–0.28, so span localization is weak.
- **SpeechQE** (EMNLP 2024): end-to-end speech QE beats an ASR+text-QE cascade only marginally (human DA 0.509 vs 0.503), on two European pairs. Absolute segment correlation is about 0.5.
- **Uncertainty-aware COMET** (Glushkova et al. 2021) gives confidence intervals via MC dropout or ensembles, at extra compute.
- **Quality-aware decoding** (Fernandes et al. NAACL 2022) is the MT precedent for using QE to choose among candidates. It applies uniformly to every segment, not adaptively.
- **IsoChronoMeter** (WMT24) is a cheap pre-synthesis check of timing fit for dubbing.
- **Attention-map detectors** for SpeechLLMs (Findings ACL 2026) reach PR-AUC of only about 0.44 on S2TT, and ASR-trained detectors do not transfer to S2TT.

### 6. TTS evaluation frameworks and long-form
- **TTSDS and TTSDS2** are distributional and system-level, so they cannot gate one segment. TTSDS2 explicitly excludes long-form audio over 30 s.
- **EmergentTTS-Eval** (NeurIPS 2025) uses an LALM judge with pairwise ranking. It reaches ~90% Spearman with humans at system level, costs ~$50 per system, and judges sometimes hallucinate pronunciation errors.
- **Long-form benchmarks** have appeared in 2026: SwanBench-Speech (Findings ACL 2026) and SceneTTS-Bench (preprint; per-utterance timbre-drift and rate-discontinuity diagnostics for dubbing). Both are measurement-only.

## Evaluator requirements

| Evaluator | Needs reference? | Languages (validated) | Known validity limits | Runs on CPU / Apple Silicon? |
|---|---|---|---|---|
| DNSMOS / DNSMOS P.835 | No | Trained on DNS Challenge data (language not stated in what I read) | Built for noise suppression; TTS-MOS Spearman 0.31–0.57 (TTSDS2) | Yes: ONNX, 16 kHz, 9.01 s windows (reference script) |
| NISQA (v2 / NISQA-TTS) | No | Not stated in what I read | Built for telephony distortions; TTS-MOS Spearman ≤0.05 and negative in the wild (TTSDS2); ≈0 or negative vs S2ST preference (COMPASS) | Yes (PyTorch; resamples to 48 kHz); weights CC BY-NC-SA |
| UTMOS (VMC22) | No | Trained on English BVCC; Chinese OOD track; French zero-shot SRCC <0.35 on one sub-track (VMC23) | Weak per utterance on near-human TTS; collapses out of domain (−0.12 Wild) | Yes, 16 kHz, wav2vec2-base (CPU/MPS feasible) |
| UTMOSv2 | No | English-only training data | Utterance SRCC 0.58–0.61 on high-quality TTS; domain ID undefined for unseen data | CPU slow (SSL + image backbone, 5× TTA); MPS likely feasible (not tested) |
| TorchAudio-Squim objective (STOI/PESQ/SI-SDR) | No | DNS Challenge data (language not stated) | Estimates enhancement metrics, not naturalness; 7.39M params, 40.27 GMACs per 5 s | Yes, PyTorch, 16 kHz |
| TorchAudio-Squim subjective (NORESQA-MOS) | **Needs a non-matching clean reference** (any clean speech) | Not stated | Best non-distributional MOS proxy in TTSDS2 (0.48–0.68), still moderate | Yes, 16 kHz |
| Audiobox Aesthetics | No | Not extracted | Wild/Kids domains ≈0–0.35 (TTSDS2) | Yes (PyTorch; size not checked) |
| Uncertainty-aware MOS | No | Not stated | Research code; not multilingually validated | Likely (MC dropout = N forward passes) |
| ECAPA-TDNN cosine SIM | Needs a reference audio of the target speaker | VoxCeleb training | Confounded by duration, noise and EQ; ignores rhythm; cross-lingual confound untested | Yes, 16 kHz, light |
| WavLM-Large SV cosine / windowed wSIM | Needs reference speaker audio | Same caveats as ECAPA | Utterance SIM hides mid-segment drift (LACI) | Yes but heavier than ECAPA (size not verified here); MPS likely feasible |
| Learned SIM→MUSHRA (Deja 2022) | Needs speaker reference | Not stated | 0.78 Pearson per utterance; needs trained mapper | Yes |
| ASR round-trip WER/CER (Whisper / Parakeet / wav2vec2) | Needs the intended text (available in OMNICAST) | Whisper is multilingual, but WER depends on normalization (Indic pitfalls) | ASR-family coupling; hallucinates on silence and non-speech; overconfident; WER is not comprehension | Whisper via whisper.cpp / MLX on Apple Silicon; use a different family for reporting |
| COMET (reference-based) | Needs a reference translation | XLM-R languages; WMT training pairs | Not usable at runtime (no reference) | CPU slow; MPS feasible |
| CometKiwi (QE) | No (source + MT) | XLM-R/InfoXLM languages; best-validated on WMT22 QE pairs | Segment-level correlation moderate; scores uncalibrated; gated licence | CPU feasible for base size; XL/XXL heavy |
| xCOMET (with or without reference) | Optional | 36 DA pairs / 14 MQM pairs in training | Error-span F1 ≈0.27; over-relies on references; XL/XXL size | Heavy; MPS borderline |
| SpeechQE (E2E) | No (source speech + translation) | Es→En, En→De only | Human DA correlation ≈0.51; Common Voice domain | 7B LLM: not practical on CPU |
| IsoChronoMeter | No (source + translation text) | Depends on a TTS duration predictor per language | Text-level estimate of duration | Yes |
| Attention-map hallucination detector | No (needs white-box SpeechLLM) | En/De/Fr/Es FLEURS | PR-AUC ≈0.44 on S2TT; task-specific training | Depends on host model |
| Vox-Evaluator | Needs target text | English | Utt-PCC 0.541; synthetic training labels | Not reported |
| LACI alignment-head monitor | No (white-box TTS) | English (call-center prompts) | Thresholds unpublished; one dataset | Inference-time, negligible claimed overhead (unquantified) |
| TTSDS / TTSDS2 | Needs a real-speech reference *distribution* (not a paired reference) | English domains validated; 14-language benchmark | System-level only (~50–100 samples); excludes >30 s | CPU-bound, compute-heavy |
| LALM judge (EmergentTTS-Eval) | Pairwise vs a baseline system | English text plus 15 languages as embedded foreign words | System-level agreement ~90%; judge hallucinates errors; ~$50 per system | API only (Gemini 2.5 Pro) |

## Novelty overlap assessment

**Bottom line: Partial overlap. The closest prior work is in direction A, but no paper found does the full contribution.** No paper I found combines all of the following in one policy:
- (i) multiple heterogeneous evaluators covering translation QE, ASR round-trip, speaker, prosody/boundary, timing and acoustics;
- (ii) per-segment uncertainty;
- (iii) a choice among *heterogeneous* corrective actions (re-TTS / retranslate / rechunk / realign / human);
- (iv) verification after the fix;
- (v) a quality-vs-compute comparison against fixed pipelines and full regeneration, in a long-form *multilingual* translation-to-speech pipeline.

Closest evidence:
1. **Taming Long-form TTS (LACI, 2026 preprint).** Detect, roll back, regenerate a localized span in long-form TTS. It reports worst-of-N WER improvements and a catastrophic-failure rate dropping from 26% to <1%, and claims negligible overhead. **Overlap with A (TTS-only, single action), B (identity drift via wSIM), and C (overhead claim).** English only, no translation, no action selection, compute not quantified.
2. **Vox-Evaluator (AAAI 2026).** Evaluator-driven error-span localization, then mask-and-regenerate, then re-evaluation for 2 iterations. **Overlap with A** (detect, localize, selective regenerate, verify) for short English TTS with a single action. No compute-vs-quality analysis.
3. **Best-of-N TTS is Confounded by ASR Family (ICML-W 2026).** ASR-verifier-based selection plus cross-family ensembles. **Overlap with A/C** (verifier-driven selection, N-candidate compute). It is also a methodological warning for OMNICAST's own evaluation.
4. **Quality-Aware Decoding for NMT (NAACL 2022).** QE-driven N-best reranking/MBR for MT. **Overlap with A/C** on the translation side, but uniform rather than adaptive, and text-only.
5. **COMPASS (2026 preprint)** and **Uncertainty-aware MOS / COMET.** COMPASS supplies a multilingual, validated metric subset with 2.5× cheaper evaluation, and the uncertainty papers supply the confidence estimates. These are building blocks for the policy, not the policy itself.

Gaps the evidence supports (candidate novelty, still to be cross-checked against the other streams):
- No validated **segment-level** evaluator for naturalness in non-English TTS. VMC2023 French and COMPASS both show MOS-predictor failure.
- Cross-lingual speaker-similarity confounds are untested (Carbonneau et al. list language as out of scope).
- Long-form evaluation is acknowledged as missing (TTSDS2 excludes >30 s; COMPASS clips ≤30 s miss voice drift).
- No paper selects among *multiple* corrective action types per segment, or reports compute-normalized quality for selective vs full regeneration in a translation-to-speech pipeline.

Not found despite searching (absence ≠ proof): an automatic-dubbing paper with per-segment QE-triggered retranslation/re-synthesis and a compute trade-off. An extended search turned up only adjacent work: Negri et al. COLING 2014 ASR QE, round-trip-translation QE (arXiv 2111.00554), and a 2026 benchmark using ASR-mismatch regeneration for data construction (arXiv 2609.09852, not verified in detail).

### Search queries used
- "speaker similarity metric voice cloning evaluation cosine similarity speaker embedding unreliable correlation human judgments arXiv"
- "WER as intelligibility metric for TTS evaluation pitfalls ASR model choice text normalization arXiv"
- "TTS hallucination detection skipping repetition mispronunciation LLM-based TTS arXiv"
- "EmergentTTS-Eval arXiv; TTSDS2 benchmark arXiv 2025"
- "\"Best-of-N TTS Evaluation is Confounded by ASR\" arXiv"
- "SpeechQE estimating quality of direct speech translation arXiv EMNLP 2024"
- "Whisper hallucination non-speech audio investigation arXiv; Careless Whisper speech-to-text hallucination harms"
- "TTS sampling selection rerank candidates using MOS predictor ASR CER speaker similarity regenerate failed utterances arXiv"
- "agentic speech generation pipeline evaluator feedback loop regenerate segments quality verification dubbing arXiv 2025 2026"
- "hallucination detection speech translation end-to-end model attention internal signals arXiv"
- "Whisper confidence estimation calibration word-level confidence scores ASR arXiv"
- "long-form TTS evaluation benchmark consistency across segments speaker drift prosody arXiv"
- "uncertainty MOS prediction confidence interval utterance-level speech quality assessment arXiv"
- "automatic dubbing quality estimation evaluation segment-level isochrony speech overlap metric arXiv"
- "automatic dubbing pipeline quality estimation per-segment selective regeneration retranslate re-synthesize ASR round-trip verification compute trade-off" (extended)
- Venue/DOI checks: CometKiwi (ACL Anthology), xCOMET (TACL), DNSMOS / DNSMOS P.835 (Crossref), Vox-Evaluator (AAAI, Crossref), Careless Whisper (FAccT), plus Crossref title lookups for the remaining papers.

### Leads noted but not added (not fully verified or out of scope)
- MagpieTTS-LF (Interspeech 2026, long-form TTS): seen in Crossref only.
- "Toward Understanding and Mitigating Hallucinations in LM-Based TTS via Uncertainty-Aware ..." (IEEE TASLP 2026): seen in Crossref only.
- DialogueAgents (ICME 2025, critic loop for dialogue synthesis): verified on arXiv but excluded as a data-generation framework.
- C-Whisper (ICASSP 2025, Whisper fine-tuned for word confidence): verified on arXiv, excluded for length.
- Neekhara et al. (Interspeech 2024, monotonic alignment for LLM-TTS): verified on arXiv, excluded as a mitigation-only paper.
- Ravuri et al. (arXiv 2312.15616) and FUSE-MOS (Interspeech 2025): uncertainty-based MOS; not opened.
