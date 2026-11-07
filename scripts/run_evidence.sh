#!/usr/bin/env bash
# Regenerate every Phase-1 evidence file in dependency order, then rebuild + guard-check the review pack.
#   suite -> junit.xml, test_observations.jsonl, test_report.txt, coverage.txt
#   -> testcases.csv -> completion.json (checkpoint runs are reused unless --rerun-checkpoints) -> docx/pptx + guard
set -euo pipefail
cd "$(dirname "$0")/.."
P=review/phase1
set +e
.venv/bin/pytest -v -p no:cacheprovider --junitxml=$P/junit.xml --observations=$P/test_observations.jsonl \
  --cov=pipeline --cov=quality --cov=app --cov-report=term > $P/test_report.txt 2>&1
rc=$?
set -e
{ echo "# Extracted from review/phase1/test_report.txt (same run)"; sed -n "/tests coverage/,\$p" $P/test_report.txt; } > $P/coverage.txt
tail -1 $P/test_report.txt
[ $rc -eq 0 ] || { echo "[FAIL] test suite exit $rc (see $P/test_report.txt)"; exit $rc; }
.venv/bin/python scripts/build_testcases.py
.venv/bin/python scripts/compute_completion.py "$@"
.venv/bin/python scripts/build_review_docs.py
