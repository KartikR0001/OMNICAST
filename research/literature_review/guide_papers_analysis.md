# Analysis of supervisor-provided papers (received 2026-11-07)

Read in full from the PDFs supplied by the research guide. Venue/DOI confirmed on official pages (see RESEARCH_LOG.md). Numbers below are copied from the papers' own tables.

| # | Paper | Venue (verified) |
|---|---|---|
| 1 | Yang et al., *LongSpeech: A Scalable Benchmark for Transcription, Translation and Understanding in Long Speech* | arXiv 2601.13539 (comments: "ICASSP 2026"). The data is **not yet released**: the paper says it "will be made publicly available", with no URL. |
| 2 | Bain, Huh, Han, Zisserman, *WhisperX: Time-Accurate Speech Transcription of Long-Form Audio* | Interspeech 2023, pp. 4489–4493, DOI 10.21437/Interspeech.2023-78 |
| 3 | Zhang, Luo, Jackson, Wang, *Hierarchical Activity Recognition and Captioning from Long-Form Audio* (MultiAct) | ICASSP 2026, DOI 10.1109/ICASSP55912.2026.11461538; arXiv 2602.06765 |
| 4 | Nguyen & Sakti, *ZeST: A Zero-Resourced Speech-to-Speech Translation Approach for Unknown, Unpaired, and Untranscribed Languages* | IEEE Access 13:8638–8648 (2025), DOI 10.1109/ACCESS.2025.3527012 |

## 1. LongSpeech
**What it is.** A benchmark of over 100,000 segments of about 10 minutes each, built from existing corpora: LibriSpeech, TED-LIUM 3, SPGISpeech, VoxPopuli, Common Voice, AISHELL-2 and IWSLT, plus a "Movie-corpus". It covers 8 tasks, including ASR, S2TT, summarisation, speaker count and temporal localisation.
- In Table 3, Whisper (as a specialised ASR reference) has the best long-form ASR: non-CJK WER 0.186.
- The best S2TT BLEU is Voxtral's 30.20.
- The audio-language models specialise in one task at the expense of others.

**Relevance to OMNICAST.**
- It confirms that long-form *understanding and transcription* is an active benchmark area.
- It evaluates **no speech generation**: there is no TTS, dubbing or regeneration. Its gap statement ("maintaining semantic coherence, handling speaker and language variability") is about comprehension, not production. This supports our framing that long-form *generation* of translated speech is under-evaluated.

**Integrity caveats if it is ever used.** We cannot use it now because no data URL exists. If it is released, these caveats apply:
- §2.3 says ground-truth transcriptions are "sourced from original datasets or generated with high-quality models where human annotation is absent". Model-generated transcripts are pseudo-labels under DATA_GOVERNANCE.md §1.
- The "Movie-corpus" is TTS-synthesised (§2.2).
- Only subsets with human annotations from the original corpora could serve as ground truth, and each component corpus keeps its own licence. SPGISpeech, for example, has its own terms. **Status: UNVERIFIED / not available.**

## 2. WhisperX
**What it is.** Long-form ASR in four steps:
1. Voice activity detection (VAD, pyannote).
2. "Cut & Merge" chunks of about 30 s, cut at the point of minimum voice activation.
3. Batched Whisper decoding *without conditioning on previous text*.
4. Forced phoneme alignment with wav2vec2 for word timestamps.

On TED-LIUM, WhisperX reports WER 9.7 vs 10.5 for Whisper, with a 11.8× speed-up. Insertion error rate (IER) and 5-gram duplicates also fall: on Kincaid46, IER drops from 3.2 to 2.2 and 5-gram duplicates from 131 to 75.

**Design changes adopted from it:**
- **ASR stage on long-form audio.** LibriSpeech-Long clips are up to 4 minutes, beyond Whisper's 30 s window. OMNICAST will segment with VAD Cut & Merge (τ = 30 s) rather than rely on Whisper's sequential buffered decoding, which the paper shows drifts. Our wrapper already disables `condition_on_previous_text`, as WhisperX recommends.
- **New detectors.** IER and 5-gram-duplicate counts are cheap, reference-free signals of hallucination and repetition. They apply to the ASR stage and to the ASR round-trip of TTS output, where TTS repetition shows up as n-gram duplicates.
- **REALIGN action and timing detector.** Forced alignment gives the word timestamps needed to measure timing defects and to re-time segments.

**Limitation that matters for us.** §2.5 footnote 2 says: "We were unable to find non-English ASR to evaluate multilingual word segmentation". Word-level alignment quality outside English is therefore **unvalidated in the paper**. Our timing detector for Hindi, French, German and Spanish has to be validated on our side before it drives decisions. This adds to gap G7, segment-level detector validity outside English.

## 3. MultiAct
**What it is.** A long-form *non-speech* kitchen-activity benchmark: 8.97 h, 3-level hierarchy, captions and summaries. Annotation drafts come from GPT-4o and are then corrected iteratively by humans.

**Relevance (indirect):**
- **Annotation protocol precedent.** LLM drafts are treated as proposals that humans correct, not as labels. This matches our rule that model output is a pseudo-label until verified. A human-correction loop of this kind is a defensible protocol for our human-review subset.
- **Long-context finding.** For sub-activity sequence prediction (Table 4), short training contexts of 2–4 units give the lowest error (Eval AER 69.2–75.6), and longer contexts degrade it (87.2 at 6–8). This argues for segment-level processing with bounded neighbour context, which is how our policy operates (each segment is checked against its neighbours i−1 and i+1), rather than for whole-document models. It is evidence from a different modality, cited as motivation only.
- **Licence.** The audio is under the non-commercial EPIC-KITCHENS licence. We are not using it.

## 4. ZeST
**What it is.** Textless S2ST (Japanese→English) built from HuBERT units, Unit-BART and visually grounded pseudo-pairs, evaluated with ASR-BLEU (wav2vec2-base-960h).

**Relevance:**
- **Stage-wise degradation in a cascade.** Its Table 3 toplines are effectively a *system-level oracle-substitution ablation*. On exact pairs:
  - Text MT (mBART50): 43.21 BLEU
  - Text MT + TTS: 41.54
  - Cascade ASR-MT without TTS: 41.97
  - Full cascade ASR-MT-TTS: 40.89

  Each stage's contribution to final loss is measured by swapping a stage's input for gold text. **This is a published precedent for our attribution methodology**, which applies the same idea *per segment* and uses the result to pick a corrective action. The difference is granularity (corpus → segment) and use (reporting → decision-making).
- **Evaluator family.** ASR-BLEU depends on the evaluator ASR. ZeST uses wav2vec2-base-960h, which is English-only, and that is fine for its English target. For our non-English targets we need a held-out multilingual ASR from a different family than the in-loop one, as already planned with MMS vs Whisper.
- **Scope.** Sentence-level and a single language pair; no long-form, no correction loop.

## Net effect on the research plan
1. **Long-form becomes a first-class axis, consistent with the guide's emphasis.** The ASR stage gets WhisperX-style segmentation, and long-form continuity (RQ4) stays a core question.
2. **Detector set expanded** with IER-style insertion and 5-gram repetition signals.
3. **ZeST strengthens the positioning of G2.** Stage attribution by gold substitution exists at corpus level; ours is per-segment and decision-driving.
4. **G7 is reinforced.** Non-English timing/alignment validity is explicitly untested in WhisperX.
5. **Gap statement for related work.** Long-form benchmarks such as LongSpeech evaluate understanding, not generation.
