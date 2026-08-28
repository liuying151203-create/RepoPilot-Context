from __future__ import annotations

from pathlib import Path

import pytest

from repopilot_context.identity import (
    RepositoryResolutionError,
    canonicalize_repository_remote,
    resolve_repository_identity,
    resolve_repository_snapshot,
)
from tests.support import RepositoryFactory, run_git


@pytest.mark.parametrize(
    "remote",
    [
        "https://secret-token@github.com/acme/inventory.git",
        "ssh://git@github.com/acme/inventory.git",
        "ssh://git@github.com:22/acme/inventory.git",
        "git@github.com:acme/inventory.git",
        "git://github.com/acme/inventory.git",
    ],
)
def test_remote_canonicalization_removes_transport_and_credentials(remote: str) -> None:
    assert canonicalize_repository_remote(remote) == "github.com/acme/inventory"


@pytest.mark.parametrize(
    "remote",
    [
        None,
        "",
        "/srv/git/inventory.git",
        "../inventory.git",
        r"C:\repos\inventory",
        "file:///srv/git/inventory.git",
    ],
)
def test_remote_canonicalization_rejects_local_paths(remote: str | None) -> None:
    assert canonicalize_repository_remote(remote) is None


def test_same_remote_clones_share_repository_not_workspace_identity(
    git_repository: RepositoryFactory,
    tmp_path: Path,
) -> None:
    first = git_repository(
        tmp_path / "one" / "inventory",
        remote="git@github.com:acme/inventory.git",
    )
    second = git_repository(
        tmp_path / "two" / "inventory",
        remote="https://github.com/acme/inventory.git",
    )

    first_identity = resolve_repository_identity(first)
    second_identity = resolve_repository_identity(second)

    assert first_identity.repository.repository_id == (
        second_identity.repository.repository_id
    )
    assert first_identity.workspace.workspace_id != (
        second_identity.workspace.workspace_id
    )
    assert first_identity.repository.canonical_remote == "github.com/acme/inventory"


def test_worktrees_share_clean_snapshot_but_not_workspace_identity(
    git_repository: RepositoryFactory,
    tmp_path: Path,
) -> None:
    repository = git_repository(tmp_path / "source")
    worktree = tmp_path / "conversation-two"
    run_git(repository, "worktree", "add", "-b", "conversation-two", str(worktree))

    first = resolve_repository_identity(repository)
    second = resolve_repository_identity(worktree)

    assert first.repository.repository_id == second.repository.repository_id
    assert first.workspace.workspace_id != second.workspace.workspace_id
    assert resolve_repository_snapshot(first).snapshot_id == (
        resolve_repository_snapshot(second).snapshot_id
    )


def test_same_named_unrelated_repositories_do_not_collide_without_remote(
    git_repository: RepositoryFactory,
    tmp_path: Path,
) -> None:
    first = git_repository(tmp_path / "one" / "inventory")
    second = git_repository(tmp_path / "two" / "inventory")

    first_identity = resolve_repository_identity(first)
    second_identity = resolve_repository_identity(second)

    assert first_identity.repository.repository_id != (
        second_identity.repository.repository_id
    )


def test_dirty_content_changes_snapshot_even_when_status_shape_is_unchanged(
    git_repository: RepositoryFactory,
    tmp_path: Path,
) -> None:
    repository = git_repository(tmp_path / "source")
    untracked = repository / "notes.txt"
    untracked.write_text("first\n", encoding="utf-8")
    first = resolve_repository_snapshot(resolve_repository_identity(repository))

    untracked.write_text("second\n", encoding="utf-8")
    second = resolve_repository_snapshot(resolve_repository_identity(repository))

    assert first.dirty_hash is not None
    assert second.dirty_hash is not None
    assert first.dirty_hash != second.dirty_hash
    assert first.snapshot_id != second.snapshot_id


def test_provider_version_changes_snapshot(
    git_repository: RepositoryFactory,
    tmp_path: Path,
) -> None:
    repository = git_repository(tmp_path / "source")
    resolved = resolve_repository_identity(repository)

    first = resolve_repository_snapshot(
        resolved,
        provider_versions={"local": "1"},
    )
    second = resolve_repository_snapshot(
        resolved,
        provider_versions={"local": "2"},
    )

    assert first.snapshot_id != second.snapshot_id


def test_subdirectory_resolves_to_worktree_root(
    git_repository: RepositoryFactory,
    tmp_path: Path,
) -> None:
    repository = git_repository(tmp_path / "source")
    package = repository / "src" / "package"
    package.mkdir(parents=True)

    resolved = resolve_repository_identity(package)

    assert Path(resolved.workspace.path) == repository.resolve()


def test_non_git_directory_is_rejected(tmp_path: Path) -> None:
    directory = tmp_path / "plain"
    directory.mkdir()

    with pytest.raises(RepositoryResolutionError, match="not inside a Git worktree"):
        resolve_repository_identity(directory)
