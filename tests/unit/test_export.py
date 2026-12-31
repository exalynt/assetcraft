"""Where a project's copies may go."""
import subprocess

from assetcraft.game.export import may_go


def test_git_is_asked_once_for_all_of_a_projects_files(tmp_path, monkeypatch):
    subprocess.run(["git", "init", "-q", tmp_path], check=True)
    asked, run = [], subprocess.run
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: asked.append(a) or run(*a, **k))
    assert all(may_go(tmp_path, tmp_path / f"art/{n}.png") for n in range(5))
    assert not may_go(tmp_path, tmp_path / ".assetcraft/x.png") and not may_go(tmp_path, tmp_path.parent / "x.png")
    assert len(asked) == 1
