# Bugs (Real Bugs Only — None Invented)

> **Correction (audit F-01, 2026-11-07).** The previous version of this file and the old figures
> `bug_before.png` / `bug_after.png` showed text typed into `scripts/render_bug_screenshots.py`, not captured
> output; the Bug 2 audit-log line it quoted never existed in any commit, and the pre-fix code of both bugs was
> never committed. Those figures were removed. Every log quoted below was captured by actually running the
> regression tests: "before" on throwaway branches that **re-introduce the defect after the fix**
> (`repro/bug-1`, `repro/bug-2`), "after" on the fixed code. Logs: `review/phase1/bug_evidence/`; figures are
> rendered only from those files by `scripts/render_bug_screenshots.py` (log SHA-256 + commit in the footer).

## Bug 1 — `_git_tree()` staged files in the live git index

| Field | Detail |
|---|---|
| Found | 2026-11-07, Phase-0b code review (before the first commit — the pre-fix code is not in git history) |
| Root cause | `experiments/runlog.py:_git_tree()` ran `git add -A` / `git write-tree` against the live `.git/index` |
| Fix | Stage into a temporary `GIT_INDEX_FILE` seeded from the real index; the live index is never touched (first committed in `f3ea168`) |
| Regression tests | `tests/test_runlog.py::test_git_tree_does_not_modify_staging_area`, `::test_git_tree_hash_includes_uncommitted_changes` |
| Reproduction | defect re-introduced at commit `eb59ad91b23a4c3e78a4c879aa5c699596719cee` (branch `repro/bug-1`) |
| Evidence | `bug1_before.log` sha256 `947b9b0eae18253bdcef283170019bb277bf1ca8caeb6c9b67c467c72d612baa`; `bug1_after.log` sha256 `c6320578e5f66c8a940c2ab1ed8890c88cd54f2c797cedb9b8557f7d20e3f2e8` (commit `fb9ed166af3acd7b5222a15c7ed909d23d7063d4`) |

Before — reproduced after the fix by re-introducing the defect (commit `eb59ad91b23a4c3e78a4c879aa5c699596719cee`), verbatim lines from `bug1_before.log`:
```text
tests/test_runlog.py::test_git_tree_does_not_modify_staging_area FAILED  [100%]
E       AssertionError: assert 'A  staged.txt\nA  unstaged.txt\n' == 'A  staged.txt\n?? unstaged.txt\n'
FAILED tests/test_runlog.py::test_git_tree_does_not_modify_staging_area - AssertionError: assert 'A  staged.txt\nA  unstaged.txt\n' == 'A  staged.txt\n?? unstaged.txt\n'
============================== 1 failed in 0.11s ===============================
```
After — fixed code (commit `fb9ed166af3acd7b5222a15c7ed909d23d7063d4`), verbatim lines from `bug1_after.log`:
```text
tests/test_runlog.py::test_git_tree_does_not_modify_staging_area PASSED  [ 50%]
tests/test_runlog.py::test_git_tree_hash_includes_uncommitted_changes PASSED [100%]
============================== 2 passed in 0.47s ===============================
```

## Bug 2 — `regenerate_single_segment()` rolled back user-edited audio after `PATCH`

| Field | Detail |
|---|---|
| Found | 2026-11-07, while running `test_T21_api_segment_edit_regenerate_and_exports` (before `app/worker.py` was first committed — the pre-fix code is not in git history) |
| Root cause | `text_edited = bool(new_tgt_text and new_tgt_text.strip() != srow["tgt_text"].strip())` is False once `PATCH` has already stored the edited text, so the new version was verified as an unedited retry and rolled back |
| Fix | `app/worker.py` `regenerate_single_segment`: an explicit `new_tgt_text` (or status `TEXT_EDITED`) sets `text_edited = True`; the edited version is committed unless the audio is empty. Note: this path skips `verify_candidate()` (audit F-14) |
| Regression test | `tests/api/test_api_endpoints.py::test_T21_api_segment_edit_regenerate_and_exports` |
| Reproduction | defect re-introduced at commit `793825f4b9b0769be4a50b3d7d1c6c4deb5ed43f` (branch `repro/bug-2`) |
| Evidence | `bug2_before.log` sha256 `81a49a96e605e27ec762a3e76e6eac5af8cacc52e1af810697b3099c6b91b423`; `bug2_after.log` sha256 `7a8c5d1a97867c3ba1fd279fa106497691dfc70a4e84839e60b4972437ce70e2` (commit `fb9ed166af3acd7b5222a15c7ed909d23d7063d4`) |

Before — reproduced after the fix by re-introducing the defect (commit `793825f4b9b0769be4a50b3d7d1c6c4deb5ed43f`), verbatim lines from `bug2_before.log`:
```text
>       assert seg0["active_version"] >= 2
E       assert 1 >= 2
FAILED tests/api/test_api_endpoints.py::test_T21_api_segment_edit_regenerate_and_exports
============================== 1 failed in 0.66s ===============================
```
After — fixed code (commit `fb9ed166af3acd7b5222a15c7ed909d23d7063d4`), verbatim lines from `bug2_after.log`:
```text
tests/api/test_api_endpoints.py::test_T21_api_segment_edit_regenerate_and_exports PASSED [100%]
============================== 1 passed in 0.66s ===============================
```
