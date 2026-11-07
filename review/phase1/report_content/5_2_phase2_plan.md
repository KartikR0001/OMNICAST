> Draft, not used in the generated report. Week numbers below are Phase-2 planning targets, not dates of completed work (audit F-09).

# 5.2 Phase-2 Research and Engineering Plan (Direction A′)

With the Phase-1 engineering foundation, rule-based repair policy v0, and dataset manifests locked at `checkpoint-c3`, Phase-2 focuses on our core scientific contribution (**Direction A′: Learned Stage-Attribution and Budget-Constrained Selective Repair**):

1. **Stage-Attribution Classifier via Oracle Substitution (Weeks 9–10):**
   - Using `FLEURS` parallel validation data (`en`, `hi`, `fr`, `de`, `es`), construct controlled counterfactual cascades by substituting gold source transcripts (oracle ASR) and gold target translations (oracle MT) to obtain ground-truth blame labels ($\text{ASR fault}$ vs. $\text{MT fault}$ vs. $\text{TTS fault}$) whenever a synthesized segment fails quality gates.
   - Train a lightweight attribution model over joint stage features (`WhisperMLX` avg log-prob and no-speech probability, `NLLB` sequence score and length ratio, `MMS-1B` CTC CER, and acoustic clipping/silence ratios) to predict which stage caused the defect without requiring reference text at inference time.
2. **Budget-Constrained Knapsack Repair Policy (Weeks 11–12):**
   - Formulate document-level repair across an $M$-segment long-form recording as a budgeted optimization problem under wall-clock/compute budget $B$: select segment-action pairs $(i, a) \in \{\text{REGENERATE\_TTS}, \text{RETRANSLATE}\}$ that maximize expected quality gain per unit compute $\Delta \hat{Q}(i, a) / c(a)$, replacing the greedy per-segment rule table of Policy v0.
3. **Cross-Segment Speaker & Boundary Continuity (Weeks 12–13):**
   - Integrate windowed speaker-embedding cosine similarity (`WavLM`/`ECAPA-TDNN`) and Prosodic Boundary Discontinuity (`dF0`, `dEnergy` across splice points) into Module-2 so long-form regeneration preserves voice identity and prosodic flow across adjacent segments.
4. **Held-Out Evaluation on Locked Test Splits (Weeks 14–15):**
   - Unlock `FLEURS test` and `LibriSpeech-Long test-clean` for the first and only time after freezing all Phase-2 hyperparameters on `validation`, comparing Open-Loop Cascade vs. Best-of-$N$ Uniform Reranking vs. Phase-1 Rule Policy v0 vs. Phase-2 Attribution + Knapsack Policy (Direction A′) along quality-versus-compute Pareto frontiers.

