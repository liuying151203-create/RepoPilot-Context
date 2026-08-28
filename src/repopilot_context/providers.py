"""Provider protocol implemented by local and external intelligence backends."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from repopilot_context.contracts import (
    Capability,
    ContextRequest,
    ContextResult,
    IndexRequest,
    IndexResult,
)


@runtime_checkable
class RepositoryContextProvider(Protocol):
    """Minimal provider boundary for the first vertical slice."""

    name: str
    capabilities: frozenset[Capability]

    async def index(self, request: IndexRequest) -> IndexResult:
        """Build or refresh provider data for a repository snapshot."""

        ...

    async def context(self, request: ContextRequest) -> ContextResult:
        """Return task-focused repository evidence."""

        ...
