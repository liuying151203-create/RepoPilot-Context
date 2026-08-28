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
    "RepositorySnapshot",
    "WorkspaceIdentity",
]
