"""Resolve stable repository, workspace, and content snapshot identities."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlparse

from repopilot_context.contracts import (
    RepositoryIdentity,
    RepositorySnapshot,
    WorkspaceIdentity,
)

_IDENTIFIER_HEX_LENGTH = 32
_NETWORK_SCHEMES = frozenset({"git", "http", "https", "ssh"})
_SCP_REMOTE = re.compile(r"^(?:[^@/\s]+@)?(?P<host>[^:/\s]+):(?P<path>.+)$")
_WINDOWS_ABSOLUTE_PATH = re.compile(r"^[A-Za-z]:[\\/]")
_DEFAULT_PORTS = {"git": 9418, "http": 80, "https": 443, "ssh": 22}


class RepositoryResolutionError(ValueError):
    """Raised when a path cannot be resolved as a Git worktree."""


@dataclass(frozen=True, slots=True)
class ResolvedRepository:
    """Repository-level and concrete workspace identities resolved together."""

    repository: RepositoryIdentity
    workspace: WorkspaceIdentity


def _git_text(repository: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(repository), *args],
            capture_output=True,
            check=False,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    value = result.stdout.strip()
    return value if result.returncode == 0 and value else None


def _git_bytes(repository: Path, *args: str) -> bytes | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(repository), *args],
            capture_output=True,
            check=False,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout if result.returncode == 0 else None


def _content_id(prefix: str, value: str | bytes) -> str:
    encoded = value.encode() if isinstance(value, str) else value
    digest = hashlib.sha256(encoded).hexdigest()[:_IDENTIFIER_HEX_LENGTH]
    return f"{prefix}_{digest}"


def _normalized_local_path(path: Path) -> str:
    value = str(path.resolve())
    return os.path.normcase(value)


def canonicalize_repository_remote(value: str | None) -> str | None:
    """Return a credential-free, transport-neutral host/path Git identity."""

    if not value:
        return None
    remote = value.strip()
    if not remote or remote.startswith(("/", "./", "../", "~/")):
        return None
    if _WINDOWS_ABSOLUTE_PATH.match(remote):
        return None

    scp_match = _SCP_REMOTE.match(remote) if "://" not in remote else None
    if scp_match:
        host = scp_match.group("host").casefold()
        path = scp_match.group("path")
    else:
        parsed = urlparse(remote)
        if parsed.scheme.casefold() not in _NETWORK_SCHEMES or not parsed.hostname:
            return None
        scheme = parsed.scheme.casefold()
        host = parsed.hostname.casefold()
        try:
            port = parsed.port
        except ValueError:
            return None
        if port is not None and port != _DEFAULT_PORTS.get(scheme):
            host = f"{host}:{port}"
        path = parsed.path

    normalized_path = re.sub(r"/+", "/", unquote(path).replace("\\", "/"))
    normalized_path = normalized_path.strip("/")
    if normalized_path.casefold().endswith(".git"):
        normalized_path = normalized_path[:-4]
    return f"{host}/{normalized_path}" if normalized_path else None


def _canonical_remote(repository: Path) -> str | None:
    remote_names = _git_text(repository, "remote")
    candidates = remote_names.splitlines() if remote_names else []
    ordered_names = [
        name
        for name in ("origin", "upstream", *sorted(candidates))
        if name in candidates
    ]
    for name in dict.fromkeys(ordered_names):
        canonical = canonicalize_repository_remote(
            _git_text(repository, "remote", "get-url", name)
        )
        if canonical:
            return canonical
    return None


def _dirty_hash(workspace: Path) -> str | None:
    status = _git_bytes(
        workspace,
        "status",
        "--porcelain=v1",
        "-z",
        "--untracked-files=all",
    )
    if status is None:
        raise RepositoryResolutionError(f"failed to inspect Git status: {workspace}")
    if not status:
        return None

    digest = hashlib.sha256()
    digest.update(b"status\0")
    digest.update(status)
    diff = _git_bytes(workspace, "diff", "--binary", "--no-ext-diff", "HEAD", "--")
    if diff is None:
        diff = _git_bytes(workspace, "diff", "--binary", "--no-ext-diff", "--cached")
    digest.update(b"diff\0")
    digest.update(diff or b"")

    untracked = _git_bytes(
        workspace,
        "ls-files",
        "--others",
        "--exclude-standard",
        "-z",
    )
    for encoded_path in sorted((untracked or b"").split(b"\0")):
        if not encoded_path:
            continue
        relative_path = encoded_path.decode(errors="surrogateescape")
        file_path = workspace / relative_path
        digest.update(b"untracked\0")
        digest.update(encoded_path)
        digest.update(b"\0")
        if file_path.is_symlink():
            digest.update(os.readlink(file_path).encode(errors="surrogateescape"))
            continue
        try:
            with file_path.open("rb") as stream:
                while chunk := stream.read(1024 * 1024):
                    digest.update(chunk)
        except OSError as exc:
            raise RepositoryResolutionError(
                f"failed to hash untracked workspace file: {relative_path}"
            ) from exc
    return digest.hexdigest()


def resolve_repository_identity(path: Path) -> ResolvedRepository:
    """Resolve logical repository and concrete Git worktree identities."""

    requested_path = path.expanduser().resolve()
    if not requested_path.is_dir():
        raise RepositoryResolutionError(f"repository path is not a directory: {path}")

    top_level = _git_text(requested_path, "rev-parse", "--show-toplevel")
    if not top_level:
        raise RepositoryResolutionError(f"path is not inside a Git worktree: {path}")
    workspace = Path(top_level).resolve()
    common_dir_value = _git_text(
        workspace,
        "rev-parse",
        "--path-format=absolute",
        "--git-common-dir",
    )
    if not common_dir_value:
        raise RepositoryResolutionError(f"failed to resolve Git common-dir: {path}")
    common_dir = Path(common_dir_value).resolve()
    canonical_remote = _canonical_remote(workspace)
    repository_key = (
        f"remote:{canonical_remote}"
        if canonical_remote
        else f"common-dir:{_normalized_local_path(common_dir)}"
    )
    repository_id = _content_id("repo", repository_key)
    workspace_id = _content_id(
        "ws",
        f"{repository_id}\0{_normalized_local_path(workspace)}",
    )
    revision = _git_text(workspace, "rev-parse", "--verify", "HEAD")

    return ResolvedRepository(
        repository=RepositoryIdentity(
            repository_id=repository_id,
            canonical_remote=canonical_remote,
            common_dir=str(common_dir),
        ),
        workspace=WorkspaceIdentity(
            workspace_id=workspace_id,
            repository_id=repository_id,
            path=str(workspace),
            revision=revision,
            dirty_hash=_dirty_hash(workspace),
        ),
    )


def resolve_repository_snapshot(
    resolved: ResolvedRepository,
    *,
    parser_schema_version: int = 1,
    provider_versions: dict[str, str] | None = None,
) -> RepositorySnapshot:
    """Create a deterministic content snapshot for indexing and freshness checks."""

    versions = dict(sorted((provider_versions or {}).items()))
    snapshot_payload = {
        "repository_id": resolved.repository.repository_id,
        "head_sha": resolved.workspace.revision,
        "dirty_hash": resolved.workspace.dirty_hash,
        "parser_schema_version": parser_schema_version,
        "provider_versions": versions,
    }
    canonical_payload = json.dumps(
        snapshot_payload,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )
    return RepositorySnapshot(
        snapshot_id=_content_id("snap", canonical_payload),
        repository_id=resolved.repository.repository_id,
        workspace_id=resolved.workspace.workspace_id,
        head_sha=resolved.workspace.revision,
        dirty_hash=resolved.workspace.dirty_hash,
        parser_schema_version=parser_schema_version,
        provider_versions=versions,
    )
