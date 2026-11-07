# Test validity (§8) — audit 20261107-1544

## 8.1 Re-run
`COVERAGE_FILE=audit/…/work/.coverage .venv/bin/pytest -v -p no:cacheprovider --junitxml=audit/20261107-1544/junit.xml --cov=pipeline --cov=quality --cov=app --cov=ai --cov=orchestration`
→ **32 passed, 1 warning in 52.30 s** (full log `work/pytest_run1.txt`). No `slow` marker exists; the real-model tests (T19, T21, T22) ran.
Coverage of pipeline+quality+app: 1,051 statements, 142 missed = 86 % (claim: 1,049/142/86 % — VERIFIED; +2 statements from commit 1976a1c). `ai/tts/chatterbox_*` 0 % covered (Chatterbox path untested).

## 8.2 Vacuity inspection (assert counts via AST)
All 32 tests contain ≥1 assert or `pytest.raises`; none `assert True`, none skip/xfail, no try/except swallowing (T22 `try/finally` closes registry only). Classification:
- **strong**: T01–T06, T09–T17, T19–T21, T25 (fixture guard raises), T26, T28–T32.
- **weak**: T07/T08 (labelled boundary but test 201 MB / 61 min, not the exact 200 MB / 60 min limits); T18 (only checks config parsing, not that provider swap changes behaviour — the swap does *not* work, F-12); T22 (asserts existence, sample rate, non-null CER — no quality bound); T27 (single assert on hash inequality).
- **vacuous**: none.
- T16/T17 use injected fake `tts_fn` — test-only doubles of a dependency, not of the unit under test (acceptable).

## 8.3 Mutation testing
**NOT AUDITED** — time/compute budget consumed after the sub-auditors hit the API rate limit; also must run on a copy (read-only rule). Recommended: `mutmut` on quality/policy.py and quality/repair.py first (threshold `>=`/`>`, rollback branch).

## 8.4 Requirement mapping
design/traceability.csv maps R1–R12. Every requirement has ≥1 strong test except **R12** (only T18, weak — and the behaviour it claims fails, F-12) and **R10** (T19 checks 202 + completion; the "<150 ms" latency in testcases.csv is not asserted in code — not verified).

## 8.5 testcases.csv "actual" column
Re-derived rows (seeded order not needed — all inspected): T01–T21, T23–T32 actuals are consistent with what the tests assert. **T22 is not**: the test runs `fleurs_en_val_1531.wav`, but the row claims clip 1548 with CER 0.036 / 0.015 that appear in no log or DB (S0, F-02).

## 8.6 Fixture isolation
`tests/test_acquisition_common.py::test_manifest_fixture_path_guard` passes and uses `pytest.raises(FixtureInManifestError)` twice → guard proven to fire on a fixture path (VERIFIED by passing test). Manifests contain 0 fixture paths (work/data/manifest_check.json).
