"""R-ID: infrastructure (reproducibility). Regression test for bugs.md #1 (_git_tree mutated the live index)."""
import subprocess

from experiments.runlog import _git_tree


def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


def test_git_tree_does_not_modify_staging_area(tmp_path, observe):
    _git(tmp_path, "init", "-q")
    (tmp_path / "staged.txt").write_text("a")
    (tmp_path / "unstaged.txt").write_text("b")
    _git(tmp_path, "add", "staged.txt")
    before = _git(tmp_path, "status", "--porcelain")

    info = _git_tree(tmp_path)

    assert "error" not in info, info
    assert len(info["worktree_tree_hash"]) == 40
    after = _git(tmp_path, "status", "--porcelain")
    assert after == before  # unstaged.txt still untracked
    observe(status_before=before.splitlines(), status_after=after.splitlines())


def test_git_tree_hash_includes_uncommitted_changes(tmp_path, observe):
    _git(tmp_path, "init", "-q")
    (tmp_path / "f.txt").write_text("v1")
    h1 = _git_tree(tmp_path)["worktree_tree_hash"]
    (tmp_path / "f.txt").write_text("v2")
    h2 = _git_tree(tmp_path)["worktree_tree_hash"]
    assert h1 != h2
    observe(hash_v1=h1, hash_v2=h2)

