> **SUPERSEDED 2026-11-07 (Phase-1 finish B1).** Replaced by `review/phase1/completion_weights.md`, the table pre-declared in the Phase-1 build prompt. The equal-weights result (72.2%) is withdrawn in `ERRATA.md`. Kept for the record.

# Completion weight table (`design/completion_weights.csv`)

**Owner decision D4 (2026-11-07): equal weights.** The weight table referenced by the Phase-1 build prompt is
not in the repository or in any recorded session (audit finding F-16). The owner chose equal weights instead:
every item below has weight 1.

- Phase-1 items: the twelve requirements R1–R12 (rows of `design/traceability.csv`) and the test-suite item.
- Phase-2 items: the five work packages WP0–WP4 of the Phase-2 plan (report Table 8). They always count as 0
  in Phase-1.

Rules applied by `scripts/compute_completion.py`:
- A requirement is PASS only if it has at least one mapped test (`design/traceability.csv` `test_ids`, resolved to
  pytest functions through the catalog in `scripts/build_testcases.py`) and every mapped test passed in the junit
  file being scored. A mapped test that is missing at that commit counts as not passed.
- TESTSUITE is PASS only if the junit file holds at least 25 tests and none failed, errored or was skipped.
- Completion % = (sum of weights of PASS items) / (sum of all weights) × 100.

This table is the owner's choice, not a measurement; a different table gives a different percentage.
