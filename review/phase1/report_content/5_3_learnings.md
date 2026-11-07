# 5.3 Practical Learnings and Engineering Reflections

Building and validating OMNICAST Phase-1 on real multilingual speech data yielded four concrete engineering lessons:

1. **Independent Evaluator Architecture Matters More Than Model Size:**
   - During E0 pilot testing (`20261107T083326Z_E0_pilot`), we observed that encoder-decoder ASR (`Whisper`) and CTC ASR (`MMS-1B-all`) exhibit complementary failure modes on synthetic speech: when `ChatterboxTTS` entered an alignment repetition loop on French (`flores_id=1514` and `1531`), the duration ratio (`D2 = 3.52` and `4.80`) and held-out CTC CER (`D1`) immediately flagged the anomaly without relying on self-confirming decoding priors.
2. **Autoregressive Zero-Shot TTS Tail-Looping vs. Deterministic VITS:**
   - Measuring real wall-clock latency and token step counts (`tts_steps` up to `904`, `RTF = 3.07–3.81`) revealed that autoregressive zero-shot voice cloning (`ChatterboxTTS`) can stall on cross-lingual prompts, whereas non-autoregressive VITS (`facebook/mms-tts-*`, `RTF ≈ 0.03`) provides deterministic duration prediction and $100\times$ higher throughput for batch dubbing. Supporting both backends behind a config-driven `ModelRegistry` (`R12`) proved essential for balancing interactive turnaround with voice-cloning capability.
3. **Verification Before Commit Prevents "Repair Regression":**
   - Stochastic TTS re-synthesis with a new random seed is not guaranteed to improve intelligibility; on short or numeric segments, a retry can occasionally introduce a new pronunciation error. Enforcing `verify_candidate()`—which requires active defect flags to strictly drop and CER not to worsen before updating `active_version`—guaranteed monotonic quality across all repair attempts while keeping prior `.wav` versions intact on disk (`R11`).
4. **State Isolation in Reproducibility Tooling and UI-Driven Regeneration:**
   - Writing unit and API regression tests early exposed two subtle stateful bugs: `runlog._git_tree` mutating the live git staging index during experiment logging (**Bug 1**), and `regenerate_single_segment` misclassifying two-step UI text edits (`PATCH` followed by `POST /regenerate`) as unedited retries (**Bug 2**). Both were caught and resolved with automated regression tests before full integration.

