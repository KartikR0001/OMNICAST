# Stream 4: Adaptive repair, verifier-guided regeneration, and quality-aware orchestration

Date of search: 2026-11-07. Companion CSV: `stream4_adaptive_repair.csv` (28 rows, all VERIFIED against arXiv / ACL Anthology / ISCA archive / PMLR / ICLR proceedings / NeurIPS virtual pages).

Integrity notes
- Every row in the CSV was checked by opening its official page. The "results" fields only contain numbers read from the abstract or HTML full text. Everything else is marked "see paper (not extracted)".
- Venue caveats: Vox-Evaluator is listed as AAAI 2026 on Underline (DOI 10.1609/aaai.v40i39.40636), under a slightly different title. The AAAI OJS page was bot-blocked, so the AAAI author list was not checked directly. VoiceCraft (ACL 2024) and Tomani et al. (ACL 2024) venues come from the arXiv comments field. Snell et al. appear in ICLR 2025 under a slightly different title than their arXiv version. For "Best-of-N ... ASR Family Alignment", the ICML 2026 workshop venue comes from the arXiv comments only. The NeurIPS 2026 entry is a workshop poster. Le et al. (2016) was "submitted to MT Journal" and its publication was not verified.
- These were verified but left out of the CSV to stay near the target size. They are lower-relevance or duplicative: PodAgent (arXiv:2503.00455), MultiActor-Audiobook (arXiv:2505.13082), MAATS (arXiv:2505.14848), Chronopoulou et al. 2023 (arXiv:2302.12979, venue not confirmed), Federico et al. 2020, "From Speech-to-Speech Translation to Automatic Dubbing" (IWSLT 2020, DOI 10.18653/v1/2020.iwslt-1.31), W3AR (arXiv:2511.17555), "When End-to-End is Overkill" (arXiv:2502.00377), DMOSpeech 2 (arXiv:2507.14988; the AAAI venue was seen in search results, but the page was bot-blocked so it is UNVERIFIED as a venue), A3T (ICML 2022, PMLR 162:1399-1411).
- These leads were not verified: whether the Seed-TTS, CosyVoice and VALL-E 2 technical reports document best-of-N / rejection sampling with WER/SIM (not opened, no claim made); "Dopamine Audiobook" (arXiv:2504.11002, seen only as a citation); HoliDubber (arXiv:2606.09098, not opened); the IWSLT 2026 speech-translation metrics track leaderboard. Commercial systems (ElevenLabs Dubbing Studio etc.) were not used as evidence.

## Narrative

### 1. Verifier-guided / inference-time scaling for TTS (the "regenerate TTS" action)
This primitive is now standard. Llasa (2025) formalises best-of-N and process-reward beam search with WavLM-SIM, Whisper-WER and emotion verifiers. It shows that verifiers conflict: SIM-driven search hurts WER, and a WER verifier lowers SIM slightly. Two 2026 workshop papers refine the picture. Yu & Kang show that ASR-verifier best-of-N gains are inflated when the selector and the evaluator are from the same ASR family, and recommend cross-family triangulation. Mathur et al. show that refinement steps mostly buy intelligibility while best-of-K search buys speaker identity. So for OMNICAST, "regenerate TTS with N samples, pick by ASR round-trip + SIM" is prior art, not a contribution. The paper also has to use held-out evaluator families or its numbers will be inflated.

### 2. Localised repair (the "inpaint/rechunk/realign" family)
Vox-Evaluator (AAAI 2026) is the single closest prior work to the per-segment repair loop. It localises erroneous spans in time, masks them, inpaints with F5-TTS or VoiceCraft, re-evaluates, and iterates (max 2). WER drops (e.g. VoiceCraft 7.56 -> 5.11 on Seed-TTS test-en) while SIM stays flat. LACI ("Taming Long-form TTS", Sept 2026) does online detection of skips and hallucinations from attention alignment in long-form AR TTS, then rolls back and regenerates. It reports large worst-case WER reductions (35.2% -> 3.4% on >1500-word prompts) and a sliding-window speaker-similarity metric (wSIM) for identity drift. HALCON does the same detect-mask-regenerate loop for video-to-audio. VoiceCraft and FluentSpeech supply the editing back-ends. Conclusion: "detect, localise, regenerate only the bad span, verify" is already published for TTS, including long-form TTS.

### 3. Agentic long-form audio with a critic loop
AuDirector (Interspeech 2026) runs a multi-agent podcast/radio-drama pipeline. A Critic scores each utterance, and if the score is below a threshold it triggers regeneration with a revised emotion instruction (up to N_max retries, best kept). It also includes human natural-language refinement. This is the closest "orchestration + QC loop + human-in-the-loop" system in long-form audio. It has no translation, no timing or speaker-similarity evaluators, a single action type, unreported thresholds, and no compute accounting. LVAS-Agent covers long-video sound effects with discussion-correction loops. I found no peer-reviewed or preprint multi-agent dubbing / speech-translation system with a runtime QC-and-repair loop across ASR, MT and TTS. Several targeted searches returned none, but absence of evidence is not proof.

### 4. Dubbing pipelines with selection or feedback
The HW-TSC IWSLT 2024 dubbing system already generates multiple variable-length translations and syntheses and reranks them by LSE-D and CER, so multi-evaluator reranking exists in dubbing. Won et al. (EMNLP 2025 demo) iterate translation length against a duration target, specifically to avoid repeated TTS synthesis, which is a compute-motivated action choice. X-Dubbing (Oct 2026) moves downstream-speech feedback into training via DPO and explicitly avoids inference-time candidate search, which is a competing design philosophy.

### 5. Quality-aware decoding, QE-gated correction and deferral in MT/ST
Fernandes et al. 2022 (QE reranking/MBR), Tomani et al. 2024 (cheap self-QE), Mrozinski et al. 2025 (document-level QE reranking), LLMRefine (localise-then-refine), TEaR (translate-estimate-refine), and the WMT25 Task 3 on QE-informed segment-level error correction show that QE-driven selective correction is an established MT topic. WMT25 reports that minimal editing stays hard even with quality indicators. Padmanabhan's WMT25 entry finds that whole-segment retranslation beat span post-editing, which is direct evidence on action choice. Farinhas et al. (EMNLP 2025) is the best precedent for compute-aware selective escalation: QE-gated deferral to a larger model matches large-model quality while calling it on 30-50% of inputs. Farooq & Kanojia (Oct 2026) apply a QE gate with a threshold sweep inside an S2ST pipeline on an edge device. Only the MT stage is corrected there, and QE worked "as a gate but not as a ranker". Snell et al. (ICLR 2025) is the generic precedent for per-input adaptive test-time compute.

### 6. Error localisation across cascade stages
Le, Lecouteux & Besacier (2016) do word-level QE for spoken-language translation with joint ASR+MT features and find MT features dominant. Dou et al. (2025) show that jointly refining the ASR transcript and the translation beats refining the translation alone, which implies that blame often belongs upstream. SpeechQE (EMNLP 2024) provides a speech-aware QE evaluator. I found no study that attributes final dubbed-audio errors jointly across ASR, MT and TTS (and diarization). That remains a real gap but a modest one.

### 7. Uncertainty and human-in-the-loop
Kuan et al. (2026) benchmark uncertainty estimators for audio LLMs and note that uncertainty-based adaptive inference is an open application. Maurya & Sigurgeirsson (Interspeech 2024) show that small amounts of human prosody editing help. No paper found routes speech-generation segments to human review based on calibrated uncertainty ("learning to defer" for dubbing or audiobooks).

## Novelty overlap assessment

| Candidate sub-claim | Closest prior work | Status | What remains undone (if anything) | Evidence |
|---|---|---|---|---|
| Score each generated TTS segment with ASR round-trip + speaker similarity and regenerate / pick best | Llasa (2025); Yu & Kang (2026); Mathur et al. (2026) | Confirmed overlap | Nothing at the primitive level | Llasa best-of-N/PRM with WER+SIM verifiers; BoN confound paper |
| Localise the erroneous span, regenerate only it, re-verify | Vox-Evaluator (AAAI 2026); LACI (2026); HALCON (2025) | Confirmed overlap | Applying it across translated, multi-speaker long-form output with timing constraints | Vox-Evaluator mask+inpaint, 2 iterations; LACI rollback |
| Critic-triggered per-utterance regeneration inside an agentic long-form audio pipeline, with human refinement | AuDirector (Interspeech 2026) | Partial overlap | Translation, timing and speaker-identity evaluators; multiple action types; compute reporting | AuDirector Critic + N_max retries; w/o-Critic ablation |
| Multi-evaluator reranking in dubbing (lip-sync, CER) | HW-TSC IWSLT 2024 | Partial overlap | Adaptive per-segment budget; uncertainty | Rerank by LSE-D and CER |
| QE-gated selective retranslation / escalation under compute budget | Farinhas et al. (EMNLP 2025); Farooq & Kanojia (2026); Tomani et al. (2024) | Partial overlap (text MT; MT-only stage in S2ST) | Extending gating across heterogeneous stages (ASR/MT/TTS/alignment), with audio-domain evaluators | Deferral 30-50% calls; edge S2ST threshold sweep |
| Choosing among heterogeneous corrective actions (accept / regen TTS / retranslate / rechunk / realign / human) per segment from multi-evaluator scores + uncertainty | No direct match. Nearest: AuDirector (one action), Padmanabhan (retranslate vs post-edit), Mathur et al. (search vs refine buys different dimensions) | Potential gap | A learned or rule-based policy over a multi-stage action space with stage-level blame assignment, evaluated end-to-end | Searches in md list; none returned such a system |
| Error localisation / blame assignment across ASR -> MT -> TTS for dubbed long-form audio | Le et al. 2016 (ASR vs MT); Dou et al. 2025 | Partial overlap (two-stage only) | Three/four-stage (incl. diarization, TTS) attribution feeding the action choice | Le et al. abstract; Dou et al. abstract |
| Quality-vs-compute trade-off curves vs fixed pipeline and full regeneration | Snell et al. (LLM); Farinhas et al. (MT); Llasa (uniform scaling) | Partial overlap | Pareto curves for long-form multilingual speech production with selective vs full regeneration. LACI does not compare to full regeneration or best-of-N | LACI baselines are only no-guardrail / ACI |
| Uncertainty-aware routing to human review for speech generation | Kuan et al. 2026 (audio-LLM uncertainty); Maurya 2024 (HitL prosody) | Potential gap | Calibrated deferral of segments to humans with measured human-effort savings | No paper found |
| (B) Cross-segment consistency preservation during repair | LACI wSIM (identity drift); Mrozinski (doc-level QE); Vox-Evaluator (context-conditioned inpaint) | Partial overlap | Verifying that a repaired segment stays consistent with neighbours (voice, prosody, terminology) | See rows |
| (C) Resource-aware generation under a compute budget | Snell; Farinhas; Tomani; Won et al. (avoid iterative TTS) | Partial overlap | Budgeted allocation across segments of a long-form speech job | See rows |

### Verdict
The full candidate contribution, "quality-aware adaptive orchestration", is not novel as stated at the level of components. Multi-verifier TTS regeneration (Llasa), localised repair with re-verification (Vox-Evaluator, LACI), critic-triggered regeneration in an agentic long-form audio pipeline (AuDirector), and QE-gated compute-aware escalation (Farinhas; Farooq & Kanojia) all exist. A narrower, defensible contribution would be the following. Per-segment, budget-constrained selection among heterogeneous cross-stage corrective actions (regen-TTS vs retranslate vs rechunk/realign vs defer-to-human) for long-form multilingual dubbed or translated speech, driven by stage-level error attribution and evaluator uncertainty. It would be evaluated on quality-vs-compute Pareto curves against (i) a fixed pipeline, (ii) uniform best-of-N, (iii) full regeneration, and (iv) single-action repair (Vox-Evaluator/AuDirector-style), using held-out evaluator families to avoid the selector/evaluator confound. Its novelty rests on the action-selection and attribution policy and the cross-stage compute trade-off, not on any individual evaluator or repair primitive.

## Search queries run
1. inference-time scaling text-to-speech verifier arXiv 2025
2. multi-agent automatic dubbing self-correction LLM agent pipeline arXiv
3. quality-aware decoding neural machine translation Fernandes QE reranking MBR
4. test-time scaling speech synthesis best-of-N ASR WER speaker similarity reward 2025 arXiv
5. agent-based audiobook or podcast generation pipeline quality check regenerate TTS segments arXiv 2025
6. error propagation cascaded speech-to-speech translation ASR MT TTS analysis error attribution
7. LLM agent video dubbing framework iterative refinement evaluation feedback arXiv 2025 2026
8. VoiceCraft zero-shot speech editing; FluentSpeech stutter-oriented speech editing; A3T alignment-aware acoustic text pretraining
9. uncertainty-aware routing cascade selective regeneration speech translation human review quality estimation speech translation
10. automatic dubbing pipeline LLM agents "dubbing" arXiv 2025 multi-agent speech translation lip sync evaluation
11. audiobook generation LLM agent multi-speaker long-form "audiobook" framework arXiv 2025 MultiActor OR AudioStory OR "Dopamine Audiobook"
12. automatic post-editing speech translation output OR "error correction" speech translation LLM generative correction n-best
13. AuDirector self-reflective closed-loop framework audio storytelling arXiv
14. Translate Smart, not Hard: Cascaded Translation Systems with Quality-Aware Deferral
15. speech synthesis agent critic regenerate failed segments "TTS" agentic framework WER check regenerate arXiv 2025 2026
16. zero-shot TTS error detection localization then speech editing inpainting to fix mispronounced words automatic correction
17. "video translation" OR "dubbing" agent framework LLM agents translation, voice cloning, reflection arXiv 2025 2026
18. Refinement Buys Intelligibility, Search Buys Identity: What Test-Time Compute Buys in Masked-Diffusion TTS
19. arXiv agentic speech-to-speech translation dubbing pipeline quality evaluation feedback loop retranslate regenerate "isochrony"
20. Lakew isometric machine translation automatic dubbing ICASSP; Chronopoulou jointly optimizing translations and speech timing automatic dubbing
21. Vox-Evaluator multi-level evaluator zero-shot TTS arXiv 2510.20210 authors
22. adaptive test-time compute allocation per-sample speech generation budget "best-of-N" adaptive sampling TTS early stopping verifier
23. long-form TTS segment-level hallucination detection automatic regeneration chunk audiobook production pipeline paper
24. "dubbing" "agent" arXiv 2026 LLM orchestrates ASR translation TTS evaluator refine
25. quality estimation machine translation decide which segments need human post-editing workflow study arXiv ACL "human post-editing" QE triage
26. LVAS-Agent long video audio synthesis multi-agent collaboration arXiv 2503
27. LLMRefine pinpointing and refining large language models via fine-grained actionable feedback
28. TEaR translate estimate refine self-correct LLM machine translation
29. human-in-the-loop correction synthetic speech TTS listener feedback interactive editing audiobook paper Interspeech
30. adaptive correction policy segment-level quality estimation speech-to-speech translation regenerate only low-quality segments compute budget 2026
31. DMOSpeech 2 reinforcement learning duration prediction metric-optimized speech synthesis arXiv
32. Federico "From Speech-to-Speech Translation to Automatic Dubbing" IWSLT 2020
33. "Jointly Optimizing Translations and Speech Timing" Interspeech 2023 isca-archive chronopoulou
34. FluentSpeech ... ACL Findings 2023 aclanthology; A3T ... ICML 2022 proceedings.mlr.press

Limitations of this search: web search only (no Semantic Scholar/Google Scholar forward-citation crawl). Forward-citation following was limited to links surfaced by search results (e.g. AuDirector -> PodAgent/WavJourney; Vox-Evaluator -> VoiceCraft/F5-TTS). Results from the 2026 conferences may be under-indexed.
