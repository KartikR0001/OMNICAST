# Research-gap & novelty validation (§5) — audit 20261107-1544

**Status: NOT AUDITED (external search).** The adversarial-search sub-audit was terminated by the account's API rate limit (resets 17:20 IST) before it logged any query (`search_log.csv`). No gap is classified OPEN/CLOSED by this audit. Only internal-consistency checks were possible.

## Internal-consistency checks (completed)

| gap_id | proposition | evidence for | strongest counter-evidence (internal) | classification | confidence | required change |
|---|---|---|---|---|---|---|
| Report Gap 1 "open-loop cascade fragility" | No published dubbing/S2ST cascade verifies synthesized segments per segment | report P6 | research_gap.md:15-18: Llasa, Vox-Evaluator, LACI and AuDirector verify/regenerate (confirmed overlap); HW-TSC reranks by CER | UNSUPPORTED as stated (contradicted by project's own Phase-0) | med (internal only) | Reframe as engineering requirement |
| Report Gap 2 "no verified selective repair with independent ASR + rollback" | No prior work verifies re-syntheses with an independent ASR and rolls back | report P6, slide 2 "Phase-1 closes Gaps 1 & 2" | research_gap.md:16 "Localise defective span → regenerate → re-verify … Confirmed overlap"; :22; LACI "rolls back" (related_work.md:11) | CONTRADICTED internally (S1, F-05) | med | Drop the "closes gap" claim for Phase-1 |
| Report Gap 3 / A′ / G1+G2 | No work selects among heterogeneous cross-stage corrective actions per segment under a compute budget, using stage attribution validated by oracle substitution | research_gap.md §2, §5 (falsifiable as stated) | ZeST Table 3 (corpus-level substitution) per guide analysis; Le 2016 / Dou 2025 (2-stage attribution) | NOT AUDITED (external) | — | Run §5 search before any novelty claim |
| G3–G8 | see research_gap.md §2 | | | NOT AUDITED | — | |
| Dataset gap (no long-form ST corpus with human refs) | PHASE0_VERDICT §3 | STATUS.md:39 itself defers "Stream 8" (mTEDx, Europarl-ST, MuST-C) to Phase-2, i.e. unchecked | | UNSUPPORTED (not yet searched by the project either) | low | Label it an assumption until Stream 8 is done |

## Baselines check (from plan text only)
PHASE0_VERDICT §5.1 has B0 fixed, B1 context, B2 uniform best-of-N with ASR CER, B3 full regen and B4 single-action repair. **Missing:** random selection at matched budget, and an oracle-action upper bound. The report's Table 8 (WP4) compares only "Open-Loop vs Policy v0 vs A′" and drops B2/B3/B4. S1 if not restored, because the strongest simple baseline (best-of-N with ASR verifier) is explicitly named as a risk in research_gap.md §6.3.

## Honest novelty sentence the current evidence supports
"Phase-1 implements a rule-based detect–regenerate–verify loop of a kind already published (Vox-Evaluator, LACI, AuDirector). The candidate Phase-2 contribution, attribution-driven heterogeneous action selection under a compute budget, has not yet been checked against an adversarial 2025–2026 literature search."
