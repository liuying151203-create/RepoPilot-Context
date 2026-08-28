from __future__ import annotations

from pathlib import Path

import pytest

from tests.support import RepositoryFactory, run_git


@pytest.fixture
def git_repository(tmp_path: Path) -> RepositoryFactory:
    def create(path: Path, *, remote: str | None = None) -> Path:
        path.mkdir(parents=True)
        run_git(path, "init", "-b", "main")
        run_git(path, "config", "user.name", "RepoPilot Test")
        run_git(path, "config", "user.email", "repopilot@example.com")
        (path / "app.py").write_text("value = 1\n", encoding="utf-8")
        run_git(path, "add", "app.py")
        run_git(path, "commit", "-m", "initial")
        if remote:
            run_git(path, "remote", "add", "origin", remote)
        return path

    return create
