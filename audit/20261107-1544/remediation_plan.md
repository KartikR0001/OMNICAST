# Remediation plan — audit 20261107-1544

Do not start until the owner writes `APPROVED AUDIT REMEDIATION`. Effort figures are `[ESTIMATE]`.

## A. S0 — fix before any review
1. **F-02: T22 actuals.** Regenerate `testcases.csv` T22 from a real T22 run (clip 1531), or make T22 log its outputs to `review/phase1/`. Fix report Table 6 and slide 9. 1 h.
2. **F-01: bug screenshots.** Reproduce Bug 1 and Bug 2 on a scratch branch (revert the fix, run T26/T21, capture real pytest output), commit the before/after with hashes, regenerate the figures from the captured logs, and caption honestly. If that is impossible, label Fig 4.1 "reconstructed illustration". 2–3 h. **Owner decision D1.**
3. **F-03: citations.** Verify each guide paper and every report Table 1 / slide 3 row on its primary landing page. Rebuild the table only from verified CSV rows, and add NLLB/MMS rows. 2–4 h. Requires the §4 citation audit to be re-run.

## B. S1 — blocking for review
4. F-04: correct the "123 peer-reviewed" count; complete the guide rows. 1 h.
5. F-05: reframe report Gaps 1–2; remove "Phase-1 closes gaps". 1–2 h.
6. F-06: re-state the G-1 outcome against its pre-declared criterion. 1 h. **Owner decision D2.**
7. F-07: replace the 28.82 %→5.92 % claim with a like-for-like comparison. 1 h.
8. F-08: rewrite the slide 10 leakage claim; move test transcripts out of the shared manifest. 1 h.
9. F-09: replace "Weeks 1–14" with evidenced dates. 0.5 h. **Owner decision D3.**
10. F-10: state exact repair counts. 0.5 h.
11. F-11: implement D4 back-translation, or rename D4. 2 h. **Owner decision D4.**
12. Restore baselines B2–B4 and add random-at-matched-budget and oracle to the Phase-2 plan. 0.5 h.

## C. S2/S3
F-12 registry provider keys; F-13 pin revisions and regenerate MODEL_CARDS; F-14 document the user-edit bypass; F-15 threshold derivation + `run_final.py` guard; F-16 completion-% weight table; F-17 derived-WAV hash column; F-18 overwrite guard; F-19 exact boundary tests; F-20 cross-document counts; F-21 UI/worker; F-22 owner placeholders. ~8 h total.

## D. Audit sections to re-run (NOT AUDITED here)
§4 citations (100 % scope + seeded 30, frame in `work/lit_sampling_frame.csv`); §5 adversarial gap search; §6.2–6.3, §6.7–6.8 remainder; §7.2.4 network monitoring; §7.2.5 worker kill; §8.3 mutation testing; §10 model/dataset licences; §11.4 per-tag test runs; §11.5 screenshot re-capture; §11.9 pyreverse diagram comparison; §12 evidence-tag scan; §13 secrets/upload hardening.
