# ERRATA — corrections from audit 20261107-1544

Each row corresponds to one finding in `audit/20261107-1544/findings.csv`. Corrections are additive: the original
claims stay visible in git history (commits before `f4faef7`) and in the frozen audit folder.
`commit` = the `fix(audit): <finding_id> …` commit on branch `fix/audit-20261107-1544` (`git log --grep "<finding_id>"`).

| finding_id | what was claimed | what is true | fix | commit |
|---|---|---|---|---|
| F-02 | T22 "actual": clip `fleurs_en_val_1548`, hi 7.81 s CER 0.036, fr 5.39 s CER 0.015 (report Table 6, slide 9, testcases.csv, viva_prep.md); integration.md/viva_prep.md walkthrough quoted CER 0.0364, silence 0.2179, duration ratio 1.4901 "within [0.55, 1.55]", seed 42 | T22 runs clip `fleurs_en_val_1531`; its actual values are whatever the latest run records in `review/phase1/test_observations.jsonl`. The CERs 0.036/0.015 exist in no DB row or log. C1 projects have no quality reports; v1 TTS uses seed 0; configured range is in `config/quality.yaml` | T22 asserts non-NULL CER in [0, 1] and records observations; `scripts/build_testcases.py` generates testcases.csv only from junit.xml + observations and fails if a description number is absent from the test source; slide 9 rows read from the CSV; walkthrough numbers deleted (not retyped) | F-02 |
