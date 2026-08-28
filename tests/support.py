from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Protocol


class RepositoryFactory(Protocol):
    def __call__(self, path: Path, *, remote: str | None = None) -> Path: ...


def run_git(repository: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repository), *args],
        capture_output=True,
        check=True,
        text=True,
    )
    return result.stdout.strip()
