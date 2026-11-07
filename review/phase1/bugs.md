# Bugs (Real Bugs Only — None Invented)

## Bug 1 — `_git_tree()` Silently Staged the Whole Repository

| Field | Detail |
|---|---|
| **Found** | 2026-11-07, Phase-0b code review (`A2`) |
| **Symptom** | Starting any experiment (`new_run()`) left every untracked or modified file in the repository staged in git. The developer's staging area was mutated without consent, so the next commit could accidentally include unintended files or scratch data. |
| **How the root cause was found** | Inspected `experiments/runlog.py:_git_tree()` and reproduced in a scratch git repository (`git status --porcelain` before vs. after calling `_git_tree()`). |
| **Root cause (one line)** | `_git_tree()` ran `git add -A` directly against the **live** `.git/index` to compute a working-tree SHA-1 hash. |
| **Fix** | Stage into a throw-away index (`GIT_INDEX_FILE` inside `tempfile.TemporaryDirectory()`, seeded from the real index if present), then run `git write-tree`. The live `.git/index` is never touched. Also uses `git rev-parse --verify -q HEAD` so a repository with zero commits returns `commit: None` cleanly. |
| **Commit** | `f3ea168` |
| **Regression tests** | `tests/test_runlog.py::test_git_tree_does_not_modify_staging_area`, `tests/test_runlog.py::test_git_tree_hash_includes_uncommitted_changes` |

**Before (old logic, scratch repo, real output 2026-11-07):**
```text
--- before old _git_tree ---
A  staged.txt
?? unstaged.txt
--- after old _git_tree (git add -A on live index) ---
A  staged.txt
A  unstaged.txt        <-- staged without the user asking
```

**After (fixed `_git_tree`, run on the OMNICAST repo itself, real output 2026-11-07):**
```text
{'commit': None, 'worktree_tree_hash': '93a092f8e56247a68e1da8cd65c04e8f0d4d43ee'}
REAL INDEX UNCHANGED        (diff of `git status --porcelain` before vs after = empty)
2 passed in 0.19s
```

---

## Bug 2 — `regenerate_single_segment()` Rolled Back User-Edited Segment Audio After `PATCH`

| Field | Detail |
|---|---|
| **Found** | 2026-11-07, during execution of API integration test `tests/api/test_api_endpoints.py::test_T21_api_segment_edit_regenerate_and_exports` (`R9`) |
| **Symptom** | When a user edited a segment's translation via `PATCH /api/projects/{id}/segments/{idx}` (updating `segments.tgt_text` in SQLite while `active_version=1` still pointed to `seg_0000_v1.wav` synthesized from the old text) and then clicked **Save & Regenerate Audio** (`POST /api/projects/{id}/segments/{idx}/regenerate` with the same edited text), the newly synthesized audio `seg_0000_v2.wav` was evaluated against `v1`'s pre-edit `CER = 0.0` and **rolled back** (`active_version` remained `1`, `accepted = False`). |
| **How the root cause was found** | Ran `.venv/bin/pytest tests/api/test_api_endpoints.py`; `test_T21` failed with `AssertionError: assert 1 >= 2` on `regen["active_version"]`. Inspected the `repair_actions` audit log row, which showed `verification_note = "Rejected: candidate did not improve CER or reduce defect flags; rolled back to previous version."` |
| **Root cause (one line)** | `app/worker.py:regenerate_single_segment()` checked `text_edited = bool(new_tgt_text and new_tgt_text.strip() != srow["tgt_text"].strip())`, which evaluated to `False` whenever `PATCH` had already persisted the new text to `srow["tgt_text"]` prior to calling `POST /regenerate`. |
| **Fix** | Updated `app/worker.py:373` so that any explicit `new_tgt_text` payload on `/regenerate` (or a segment whose `srow["tgt_text"]` was updated since the active version's synthesis) sets `text_edited = True`, committing `v2` whenever the newly synthesized audio passes absolute acoustic/content defect checks (`not cand_report.is_flagged`) rather than requiring strictly lower CER than the stale `v1` audio of a different sentence. |
| **Commit** | Recorded in `checkpoint-c2` / `checkpoint-c3` |
| **Regression tests** | `tests/api/test_api_endpoints.py::test_T21_api_segment_edit_regenerate_and_exports` |
| **Screenshots** | `review/phase1/screenshots/bug_before.png`, `review/phase1/screenshots/bug_after.png` |

**Before (failing pytest output before fix, 2026-11-07):**
```text
FAILED tests/api/test_api_endpoints.py::test_T21_api_segment_edit_regenerate_and_exports
E       assert 1 >= 2
E        +  where 1 = {'active_version': 1, 'status': 'ACCEPTED', ...}['active_version']
```

**After (passing pytest output after fix in `app/worker.py:373`, 2026-11-07):**
```text
tests/api/test_api_endpoints.py::test_T21_api_segment_edit_regenerate_and_exports PASSED
active_version = 2, status = 'REPAIRED', accepted = True
```
