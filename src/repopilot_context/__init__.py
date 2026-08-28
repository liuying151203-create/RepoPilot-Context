"""Agent-neutral repository intelligence contracts and services."""

from repopilot_context.contracts import (
    Capability,
    ContextItem,
    ContextRequest,
    ContextResult,
    Freshness,
    IndexRequest,
    IndexResult,
    IndexTask,
    IndexTaskState,
    ProviderAttempt,
    ProviderErrorCategory,
    RepositoryIdentity,
    RepositorySnapshot,
    WorkspaceIdentity,
)
from repopilot_context.identity import (
    RepositoryResolutionError,
    ResolvedRepository,
    canonicalize_repository_remote,
    resolve_repository_identity,
    resolve_repository_snapshot,
)
from repopilot_context.providers import RepositoryContextProvider

__all__ = [
    "Capability",
    "ContextItem",
    "ContextRequest",
    "ContextResult",
    "Freshness",
    "IndexRequest",
    "IndexResult",
    "IndexTask",
    "IndexTaskState",
    "ProviderAttempt",
    "ProviderErrorCategory",
    "RepositoryContextProvider",
    "RepositoryIdentity",
    "RepositoryResolutionError",
    "RepositorySnapshot",
    "ResolvedRepository",
    "WorkspaceIdentity",
    "canonicalize_repository_remote",
    "resolve_repository_identity",
    "resolve_repository_snapshot",
]
