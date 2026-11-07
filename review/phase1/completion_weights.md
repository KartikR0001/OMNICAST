# Completion weight table (`review/phase1/completion_weights.md`)

**Source:** pre-declared in the Phase-1 build prompt (project document, 2026-11-07, written before the build), per the
project owner. The prompt itself is not stored in this repository; the table below is copied from the owner's
instruction "APPROVED PHASE 1-FINISH-B" (2026-11-07). It replaces the improvised equal-weights table
(`design/completion_weights.md`, owner decision D4), whose result is withdrawn in `ERRATA.md`.

`scripts/compute_completion.py` parses the table below (columns item_id, phase, kind, weight). Rules: a requirement item is
PASS only if it has at least one mapped test in `design/traceability.csv` and all of them pass; the test-suite item needs
at least 25 tests, all passing; every Phase-2 item counts 0 in Phase-1. Completion % = PASS weight / total weight × 100.

| item_id | phase | kind | weight | description |
|---|---|---|---|---|
| R1 | 1 | requirement | 7 | Upload + media validation |
| R2 | 1 | requirement | 9 | ASR into timestamped segments |
| R3 | 1 | requirement | 7 | Translation |
| R4 | 1 | requirement | 9 | TTS + full-length reconstruction |
| R5 | 1 | requirement | 9 | Per-segment quality checks (D1–D4) |
| R6 | 1 | requirement | 9 | Selective repair with verification and rollback |
| R7 | 1 | requirement | 7 | Web review page |
| R8 | 1 | requirement | 4 | WAV + SRT export |
| R9 | 1 | requirement | 1 | Real backend status (R9–R12 share 4, 1 each) |
| R10 | 1 | requirement | 1 | Background jobs, HTTP 202 |
| R11 | 1 | requirement | 1 | Local-only, originals never overwritten |
| R12 | 1 | requirement | 1 | Model interfaces selected in config |
| TESTSUITE | 1 | test_suite | 5 | Test suite: at least 25 tests, all passing |
| P2-ATTR | 2 | phase2 | 7 | Stage attribution by oracle substitution |
| P2-POLICY | 2 | phase2 | 5 | Uncertainty + budget policy (A′) |
| P2-EXP | 2 | phase2 | 6 | Real-data experiments vs baselines |
| P2-CLONE | 2 | phase2 | 5 | Cloning TTS + diarization |
| P2-EDIT | 2 | phase2 | 3 | Editing / mastering |
| P2-SEC | 2 | phase2 | 4 | Security audit + deployment |

Phase-1 total 70, Phase-2 total 30.
