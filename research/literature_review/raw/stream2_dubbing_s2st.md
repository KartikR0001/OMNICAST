# Stream 2: Automatic dubbing, S2ST/S2TT, duration-aware MT, multilingual TTS, voice identity, context-aware ST

Compiled 2026-11-07 for OMNICAST. CSV: `stream2_dubbing_s2st.csv` (41 rows).

## Method and integrity notes

- I opened every paper's own page: arXiv abs, ACL Anthology, ISCA archive, PMLR, NeurIPS proceedings or Crossref/OpenAlex DOI metadata. All 41 rows are marked VERIFIED for title, authors, year and venue. Where a field came only from a search snippet or a secondary source, the cell says so. Examples: the IWSLT 2024 dubbing language pair, the Dub-S2ST and VoiceCraft-Dub evaluator lists, the SeamlessAlign hours and the Chronopoulou test-set release.
- Venue sources other than the paper page:
  - Crossref supplied the venue, pages and DOI for: Lakew ICASSP 2022, Translatotron 3 ICASSP 2024, VideoDubber AAAI 2023, CoVoST 2 Interspeech 2021, FLEURS SLT 2022, XTTS Interspeech 2024, Chadha Interspeech 2025, Javorský IWSLT 2025, KIT IWSLT 2024, VoiceCraft-Dub ICCV 2025, Dasare ICASSP 2026, HydraQE IWSLT 2026, the SeamlessM4T Nature version, and AppTek ICASSP 2025 (Crossref plus OpenAlex).
  - Chronopoulou et al. 2023 has no venue on arXiv and no conference record in Crossref, so it is recorded as an arXiv preprint.
- Full text was read (PDF text extraction or arXiv HTML) for:
  - Won et al. 2025 (EMNLP demo)
  - HW-TSC 2024 (IWSLT)
  - The IWSLT 2023 Findings dubbing section
  - The SSPO (ACL 2025) method, results and limitations
  - TransVIP results and limitations
  - COMPASS (Benchmarking S2ST) dimensions, results and limitations
  - The list of metrics in the Seamless paper

  For all other papers, only the abstract or landing page was read. Their results cells hold abstract claims only or say "see paper (not extracted)".
- Discrepancies I found:
  - HW-TSC 2024: the Anthology page lists pp. 12–16, but the PDF header shows pp. 60–64.
  - Benchmarking S2ST: the DOI shown on the Anthology page lacks the usual `v1` segment, so the DOI is marked UNVERIFIED.
  - Lakew et al.: the v1/v3 and v2 abstracts differ ("outperforms" vs "on par").
- Leads dropped or not found: no paper titled "self-refine dubbing" or describing a multi-agent dubbing system with a verification loop turned up after several searches (see the query log). LVAS-Agent (arXiv 2503.10719) appeared, but it does multi-agent long-video sound/audio synthesis, not speech translation dubbing, so I excluded it. I did not open the IWSLT 2025 Findings (2025.iwslt-1.44), which lists "subtitling and dubbing" among its tasks, so it has no CSV row.
- Column conventions:
  - `overlap_direction` names the OMNICAST direction(s) a paper touches, whether it overlaps or only provides gap evidence. `none` means the paper is background or a component.
  - "Potential gap" means the paper is closely related but leaves the OMNICAST-specific mechanism undone.

## Narrative

### 1. The Amazon/AWS automatic dubbing line (2020–2023) set up a fixed cascade

- **The cascade.** Federico et al. (IWSLT 2020) defined the reference architecture: length-preferring NMT, then prosodic alignment, then duration-controlled TTS, then audio rendering with the original background.
- **Follow-ups that refine single modules:**
  - Prosodic alignment: Federico et al. (Interspeech 2020), Virkar et al. (Interspeech 2022, off-screen)
  - Isometric MT: Lakew et al. (ICASSP 2022), Tam et al. (Interspeech 2022)
  - Joint phoneme and duration MT: Chronopoulou et al. (arXiv 2023), Pal et al. (Interspeech 2023)
- **No runtime feedback.** None of these papers has a quality-check or feedback stage at run time.
- **The one per-segment policy is rule-based.** Virkar 2022 chooses on-screen vs off-screen alignment per sentence based on mouth visibility. The choice does not depend on quality.
- **Brannon et al. (TACL 2023) matters most for policy design.** Professional dubs put naturalness and translation quality ahead of strict timing. IWSLT 2023 cites a median speech overlap of 0.731 in human dubs. A policy that regenerates whenever timing misses would therefore over-trigger, and evaluator weights should favour fidelity and naturalness.

### 2. Shared tasks (IWSLT 2022 isometric; 2023 and 2024 dubbing)

- **IWSLT 2022 isometric task:**
  - Length compliance is measured within ±10% of source length.
  - AppTek met it more than 90% of the time by selecting length-compliant hypotheses across system variants and N-best lists. This is generate, check, then select, with one constraint.
- **IWSLT 2023 dubbing task (De→En):**
  - Systems output phonemes and durations, rendered through FastSpeech2, so voice was not in play.
  - It drew only one external submission, from HW-TSC.
  - HW-TSC's approach was to generate translation candidates, predict durations and rerank by speech overlap. It won on MOS: 3.77 vs 3.43 for the best joint model.
  - Lip-sync error stayed far above the original video (LSE-D about 12 vs 7.4–7.7).
- **HW-TSC 2024 (IWSLT 2024) is the closest dubbing prior art to OMNICAST's segment-level evaluator-driven selection:**
  - It generates 4 translation variants: the original, an LLM post-edit, a "complex" version and a "simple" version.
  - It synthesizes each one, with a second TTS pass after computing the speed factor, and applies voice cloning.
  - It reranks by the average rank of LSE-D and an **ASR round-trip CER**.
  - The pause-aware variant is used for a segment only if CER does not get worse and LSE-D improves. This is a per-segment accept-if-not-worse rule.
  - Weaknesses:
    - Only two evaluators are used.
    - Selection lowered BLEU from 46.37 to 38.13 on subset 1, and nothing guards semantic fidelity.
    - Every candidate is synthesized every time, with no budget and no uncertainty estimate.
    - The only action is choosing among pre-made candidates.

### 3. LLM-era dubbing MT (2025–2026)

- **Won et al. (EMNLP 2025 demo):**
  - An iterative GPT-4o loop shortens or lengthens the translation until a predicted phoneme budget is met.
  - Candidates are selected by COMET.
  - UTMOS filtering picks voice-clone reference samples.
  - A UI lets humans review and edit translations.
  - The authors explicitly avoid iterative TTS synthesis, which they frame as a cost argument against Li et al. 2024.
  - Speech overlap rises from about 0.79 to about 0.90–0.93, while COMET falls slightly.
  - The loop checks only text-side length, with no post-synthesis verification.
- **SSPO (ACL 2025):**
  - Uses QE (KIWI-XXL, XCOMET) plus a duration penalty to build line-level preference pairs.
  - Each line is conditioned on the previously selected translations, which is cross-line context.
  - This happens at training time, not as runtime gating.
- **Other approaches:**
  - Javorský et al. (IWSLT 2025): LLM prompting for length control.
  - HOMURA (arXiv 2026): reinforcement learning for syllable-constrained translation.
  - Chadha et al. (Interspeech 2025): length tags plus length-aware beam search, which produces several length variants in one pass. This is a compute-efficient way to create candidates.
  - X-Dubbing (arXiv, Oct 2026): feeds synthesized-speech feedback into translator training.

### 4. Direct and expressive S2ST

- **The models:** SeamlessM4T (arXiv 2023; Nature 2025), Seamless/SeamlessExpressive/SeamlessStreaming (arXiv 2023), Translatotron 2 (ICML 2022), Translatotron 3 (ICASSP 2024), TransVIP (NeurIPS 2024) and Dub-S2ST (Findings EMNLP 2025). They add voice, prosody and duration preservation.
- **Their evaluation suites match OMNICAST's evaluators:**
  - ASR-BLEU (the ASR round trip)
  - WavLM speaker similarity
  - AutoPCP prosody
  - Speech-rate, pause and SLC isochrony measures
  - NISQA/UTMOS naturalness
  - BLASER 2.0 QE
- **All are evaluated per utterance.** None includes a runtime correction loop.
- **TransVIP's stated failure modes** are ones an OMNICAST verifier could catch: it sometimes changes tone (question to statement) and inserts pauses to adjust duration.

### 5. Evaluation and QE for speech translation (signals OMNICAST would reuse)

- **The QE models:** BLASER (ACL 2023), BLASER 2.0 (Findings EMNLP 2024; reference-free, and can detect hallucinations), SpeechQE (EMNLP 2024) and HydraQE (IWSLT 2026).
- **Speech-translation QE is now a shared task (IWSLT 2026 metrics track).** OMNICAST should use these models as off-the-shelf evaluators rather than claim QE as a contribution.
- **COMPASS / Benchmarking S2ST (Findings EMNLP 2026):**
  - 46 metrics across 8 dimensions.
  - For dubbing, timing metrics agree with humans at ρ ≥ 0.94.
  - Lip-sync has the lowest human agreement (α = 0.68).
  - **Its limitations section states that clips are 30 s or shorter, so "long-form issues such as voice drift and cumulative timing delays" are not captured.** This is the clearest written gap statement for direction B in my stream.
- **Dasare et al. (ICASSP 2026)** learn a fused perceptual dubbing-quality predictor (PCC > 0.75 vs MOS). Such a model could serve as OMNICAST's acceptance score.

### 6. Context-aware and long-form speech translation

- **DoCIA (Findings ACL 2025):**
  - An online agent that adds document context to ASR refinement, MT and MT refinement.
  - A determination mechanism stops excessive refinement, which amounts to a refinement acceptance gate.
  - It is the closest "agent + refine + gate" system in speech translation, but it covers text only, with no TTS, timing or voice.
- **KIT IWSLT 2024:** uniform LLM refinement of ASR and document-level MT did not help where ASR was poor. This supports targeting corrections selectively and with awareness of uncertainty.
- **McCarthy et al. (Findings EMNLP 2023):** better LLM segmentation alone gives +2.9 BLEU on long-form TED. This supports "rechunk" as a corrective action.

## Novelty overlap assessment

**What the candidate claims:** OMNICAST scores each segment with several evaluators, estimates uncertainty, picks an action per segment (accept, regenerate TTS, retranslate, rechunk, realign or human review), regenerates selectively, verifies the fix, and reports the quality-vs-compute trade-off against fixed and full-regeneration pipelines.

### Already done in this area, and by whom

| OMNICAST ingredient | Prior art (verified) | How far it goes |
|---|---|---|
| Generate candidates → score → select per segment | AppTek IWSLT 2022 (length compliance); HW-TSC IWSLT 2023 (speech overlap rerank, per IWSLT 2023 Findings); **HW-TSC IWSLT 2024 (LSE-D + ASR round-trip CER rerank; accept the pause-aware variant only if CER is not worse and LSE-D improves)** | 1–2 evaluators; one action (choose a candidate); every candidate generated; sentence-level clips |
| Iterative refine until a constraint is verified | **Won et al. EMNLP 2025 demo** (LLM loop to a phoneme budget, COMET selection, UTMOS filtering, human edit UI) | Only the length constraint is checked; text side only; post-synthesis checks avoided on purpose to save cost |
| Refinement with an accept/reject gate | **DoCIA, Findings ACL 2025** | Text-only speech translation; gate prevents over-refinement; no speech generation |
| QE and duration signals used to pick translations | SSPO, ACL 2025 | At training time only (preference data) |
| Feedback from synthesized speech into translation | X-Dubbing, arXiv Oct 2026 | At training time only |
| Fused multi-signal dubbing quality score | Dasare et al., ICASSP 2026; COMPASS, Findings EMNLP 2026 | Evaluation only; no correction |
| Segment-level reference-free speech-translation QE and hallucination detection | BLASER 2.0, SpeechQE, HydraQE | Evaluators only |
| Compute-saving alternatives to multi-candidate generation | Lakew ICASSP 2022 (no N-best); Chadha Interspeech 2025 (one-pass multi-length); Won 2025 (no iterative TTS) | Fixed efficiency choices, not budget-adaptive |

### What I did not find

Searches covered dubbing, S2ST, S2TT and isometric MT through Nov 2026. None found any of the following:

1. **A policy that chooses among different corrective actions per segment** (regenerate TTS vs retranslate vs rechunk vs realign vs human review) from multiple evaluator scores. Prior systems have one fixed action: pick a candidate, or shorten/lengthen the text.
2. **Use of uncertainty or confidence** to decide whether to act or to escalate to a human, in any dubbing or S2ST system.
3. **Post-correction verification across several dimensions at once** (semantic via ASR round trip or QE, speaker similarity, prosody, timing). HW-TSC 2024 comes closest, with two signals.
4. **A reported quality-vs-compute trade-off** of selective regeneration against fixed pipelines and full regeneration. Compute is discussed only qualitatively (Won 2025, Lakew 2022).
5. **Long-form, cross-segment evaluation or control in dubbing**: speaker and voice drift, prosodic continuity across segment boundaries, cumulative timing. COMPASS (2026) explicitly says this is not captured. All dubbing benchmarks (IWSLT 2023 and 2024, AI Hub triplets, CVSS, FLEURS, MELD-ST clips) are sentence or clip level. Cross-line context exists only on the text side (DoCIA, SSPO, KIT).

### Assessment by direction

- **A (quality-aware adaptive orchestration): partial overlap, and the gap is defensible only if framed precisely.**
  - The building blocks exist: evaluator-based reranking with an ASR round trip (HW-TSC 2024), iterative LLM refinement with a constraint check (Won 2025), and a refinement gate (DoCIA).
  - A reviewer will call "multi-evaluator rerank and regenerate" incremental over HW-TSC 2024.
  - The defensible novelty is in four parts, none found in my stream:
    - (i) choosing among different correction types per segment
    - (ii) uncertainty-driven triggering and escalation
    - (iii) verifying the fix across several dimensions
    - (iv) quality-vs-compute curves measured against full regeneration
- **B (cross-segment consistency): least covered in my stream, and the gap is stated in writing.**
  - COMPASS's limitations state it directly.
  - No dubbing or S2ST system measures or controls voice drift or prosodic continuity across segments in long-form audio.
  - Caveat: long-form TTS (stream 1) may cover part of this. B's novelty therefore depends on that stream's findings for TTS-only long-form consistency.
- **C (compute-budgeted adaptive generation): only implicit in my stream.**
  - Efficiency appears only as fixed design choices (Lakew, Chadha LABS, Won's avoidance of TTS iteration).
  - I found no budget-constrained allocation of regeneration across segments in dubbing.
  - On its own, C is a thin contribution in this area. It works best as the evaluation axis of A.

**Recommendation from this stream:** frame the contribution as **A with C as the evaluation axis**: a per-segment action-selection policy with verification and an explicit quality-vs-compute frontier. Make **B's cross-segment evaluators** (speaker drift, boundary prosody, cumulative timing) first-class signals, because that dimension is missing from every dubbing paper found here. Cite HW-TSC 2024, Won et al. 2025 and DoCIA as the closest prior art and show the difference against each.

## Search queries run (WebSearch)

1. LLM agent automatic dubbing iterative refinement verification arXiv 2025
2. isometric machine translation Lakew automatic dubbing arXiv
3. "Dubbing in Practice" large scale study human localization Brannon
4. Federico "From Speech-to-Speech Translation to Automatic Dubbing" IWSLT 2020
5. Chronopoulou jointly optimizing translations and speech timing isochrony automatic dubbing
6. IWSLT 2022 isometric spoken language translation shared task findings
7. "Jointly Optimizing Translations and Speech Timing" ICASSP 2023 ieeexplore
8. IWSLT 2023 automatic dubbing shared task findings
9. Seamless: Multilingual Expressive and Streaming Speech Translation arXiv 2312.05187
10. SeamlessM4T massively multilingual multimodal machine translation Nature 2025
11. "Joint speech and text machine translation for up to 100 languages" pubmed s41586-024-08359
12. Translatotron 2 high-quality direct speech-to-speech translation voice preservation ICML
13. Translatotron 3 speech to speech translation monolingual data arXiv
14. CoVoST 2 massively multilingual speech-to-text translation corpus Wang Interspeech 2021
15. FLEURS few-shot learning evaluation of universal representations of speech Conneau SLT 2022
16. VideoDubber machine translation with speech-aware length control video dubbing AAAI
17. automatic dubbing LLM agent multi-agent framework 2025 arXiv speech translation dubbing pipeline self-correction (extended)
18. TransVIP speech to speech translation voice isochrony preservation NeurIPS 2024
19. "dubbing" "agent" arXiv 2025 video translation LLM agents lip-sync timing review loop
20. SpeechQE estimating quality of direct speech translation EMNLP 2024
21. Virkar prosodic alignment automatic dubbing ICASSP Interspeech Amazon
22. DoCIA online document-level context incorporation agent speech translation
23. Findings of the IWSLT 2024 evaluation campaign dubbing track arXiv 2411.05088
24. "Evaluating and Optimizing Prosodic Alignment for Automatic Dubbing" Interspeech 2020 isca-archive
25. LLM length-controlled translation dubbing isochrony speech overlap 2025 arXiv iterative refinement (extended)
26. self-refine OR "iterative" automatic dubbing translation duration feedback TTS re-synthesis LLM 2024
27. agentic video dubbing framework LLM multi-agent 2026 arXiv (extended)
28. BLASER text-free speech-to-speech translation evaluation metric ACL 2023
29. XTTS massively multilingual zero-shot text-to-speech Interspeech 2024
30. video translation dubbing pipeline LLM quality estimation rerank regenerate speaker similarity ASR round-trip arXiv 2025 (extended)
31. long-form multi-speaker automatic dubbing pipeline diarization speaker consistency evaluation 2025 arXiv (extended)
32. AppTek isometric speech translation IWSLT 2022 submission length control
33. "quality-aware" OR "quality estimation" speech-to-speech translation dubbing selective regeneration segments 2026 (extended)
34. Pal "Improving Isochronous Machine Translation with Target Factors and Auxiliary Counters" Interspeech 2023
35. Tam "Isochrony-Aware Neural Machine Translation for Automatic Dubbing" Interspeech 2022
36. long-form speech translation segmentation LLM document-level context end-to-end Findings EMNLP
37. "Maintaining Prosodic Consistency in Automatic Dubbing for Better Isochrony"
38. Findings of the IWSLT 2025 evaluation campaign shared tasks dubbing

I also ran Crossref bibliographic queries (api.crossref.org) to confirm venues and DOIs for 13 titles, plus OpenAlex for the AppTek ICASSP 2025 abstract.
