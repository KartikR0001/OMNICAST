# Bugs (real bugs only — none invented)

## Bug 1 — `_git_tree()` silently staged the whole repo

| Field | Detail |
|---|---|
| Found | 2026-11-07, Phase-0b code review |
| Symptom | Starting any experiment (`new_run()`) left every untracked/modified file in the repo staged in git. The user's staging area was changed without consent, so the next commit could include unintended files. |
| How the root cause was found | Read `experiments/runlog.py:_git_tree`; reproduced in a scratch repo (output below). |
| Root cause (one line) | `_git_tree` ran `git add -A` on the **live** index to compute a working-tree hash. |
| Fix | Stage into a throw-away index (`GIT_INDEX_FILE` in a temp dir, seeded from the real index), then `git write-tree`. The real index is never written. Also uses `rev-parse --verify -q HEAD` so a repo with no commits returns `commit: null` cleanly. |
| Commit | `[TO FILL: hash after first commit — git identity not yet configured]` |
| Regression tests | `tests/test_runlog.py::test_git_tree_does_not_modify_staging_area`, `::test_git_tree_hash_includes_uncommitted_changes` |

**Before (old logic, scratch repo, real output 2026-11-07):**
```
--- before old _git_tree ---
A  staged.txt
?? unstaged.txt
--- after old _git_tree (git add -A on live index) ---
A  staged.txt
A  unstaged.txt        <-- staged without the user asking
```

**After (fixed `_git_tree`, run on the OMNICAST repo itself, real output 2026-11-07):**
```
{'commit': None, 'worktree_tree_hash': '93a092f8e56247a68e1da8cd65c04e8f0d4d43ee'}
REAL INDEX UNCHANGED        (diff of `git status --porcelain` before vs after = empty)
9 passed in 0.47s
```

