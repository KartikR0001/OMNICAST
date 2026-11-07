# 1.1 Problem Statement and Motivation

Long-form spoken content—such as university lectures, technical podcasts, interviews, and documentary narration—frequently runs from 5 to 60 minutes per recording. Translating and dubbing such content into target languages such as Hindi (`hi`) and French (`fr`) requires chaining three neural stages across dozens or hundreds of utterances:

1. **Automatic Speech Recognition (ASR)** and temporal segmentation of the source recording (`en`),
2. **Neural Machine Translation (MT)** of each transcribed segment into the target language (`hi`, `fr`, `de`, `es`), and
3. **Text-to-Speech Synthesis (TTS)** and timeline reconstruction to produce a continuous dubbed audio track and time-aligned subtitle file (`.srt`).

In existing open-loop dubbing and speech-to-speech translation (S2ST) pipelines, generation is strictly **feed-forward**: every segment produced by MT and TTS is concatenated directly into the final timeline without automated post-synthesis verification. On multi-minute recordings, this open-loop assumption fails systematically:

- **Localized synthesis and alignment failures:** Zero-shot and neural TTS models suffer from stochastic pronunciation errors, word skips, clipped waveforms, and autoregressive alignment tail-looping. In our Phase-1 E0 empirical pilot on `FLEURS` validation (`run_id = 20261107T083326Z_E0_pilot`), autoregressive TTS (`ChatterboxTTS`) exhibited token-repetition tail loops on French sentences (`flores_id=1514` and `1531`), inflating segment duration ratios to $3.52\times$ and $4.80\times$ the source duration and elevating in-loop Character Error Rate (CER) to $86.5\%$ and $134.3\%$.
- **Silent error propagation across stages:** When ASR misrecognizes a domain term, MT mistranslates a clause, or TTS mispronounces a target script token, an unverified cascade bakes the defect into the master audio file. A human editor must listen to the entire 30-minute output to locate the 5–10% of segments that failed.
- **Disproportionate re-computation cost:** Regenerating an entire long-form recording when only a small fraction of segments contain defects wastes compute and risks introducing new regressions into previously clean segments.

**OMNICAST** addresses this problem by coupling a modular long-form media dubbing pipeline (**Module-1**) with a closed-loop per-segment quality assurance and **verified selective repair** engine (**Module-2**), backed by an interactive human-in-the-loop review studio. Rather than trusting open-loop outputs or blindly overwriting segments, OMNICAST evaluates every synthesized segment with an independent held-out ASR model (`facebook/mms-1b-all` CTC), acoustic signal detectors, and duration-ratio gates; triggers targeted repair actions (`REGENERATE_TTS` or `RETRANSLATE`) up to a strict budget cap (`max_attempts = 2`); and commits a candidate repair **if and only if** verification confirms that defect flags strictly decrease without CER regression.

