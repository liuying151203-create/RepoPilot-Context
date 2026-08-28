"""Versioned domain contracts shared by providers, clients, and transports."""

from __future__ import annotations

import json
from datetime import datetime
from enum import StrEnum
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

ContractVersion = Literal[1]


class Capability(StrEnum):
    """Repository intelligence capabilities advertised by a provider."""

    REPOSITORY_MAP = "repository_map"
    CODE_SEARCH = "code_search"
    CONTEXT_GRAPH = "context_graph"


class Freshness(StrEnum):
    """Whether evidence still describes the active workspace snapshot."""

    CURRENT = "current"
    STALE = "stale"
    UNKNOWN = "unknown"


class IndexTaskState(StrEnum):
    """Persistent lifecycle states for an indexing operation."""

    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLING = "cancelling"
    CANCELLED = "cancelled"


class ProviderErrorCategory(StrEnum):
    """Stable, non-sensitive provider failure categories."""

    AUTHENTICATION = "authentication"
    CONFIGURATION = "configuration"
    INTERNAL = "internal"
    NOT_READY = "not_ready"
    RATE_LIMIT = "rate_limit"
    TIMEOUT = "timeout"
    UNAVAILABLE = "unavailable"


class ContractModel(BaseModel):
    """Strict base model with deterministic JSON serialization."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    def to_canonical_json(self) -> str:
        payload = self.model_dump(mode="json", exclude_none=True)
        return json.dumps(
            payload,
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        )


class RepositoryIdentity(ContractModel):
    """Identity shared by clones and worktrees of one logical repository."""

    schema_version: ContractVersion = 1
    repository_id: str = Field(pattern=r"^repo_[0-9a-f]{32}$")
    canonical_remote: str | None = None
    common_dir: str
    is_git: bool = True


class WorkspaceIdentity(ContractModel):
    """Identity of one concrete checkout used by an agent execution."""

    schema_version: ContractVersion = 1
    workspace_id: str = Field(pattern=r"^ws_[0-9a-f]{32}$")
    repository_id: str = Field(pattern=r"^repo_[0-9a-f]{32}$")
    path: str
    revision: str | None = None
    dirty_hash: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")


class RepositorySnapshot(ContractModel):
    """Content-addressed version of a workspace and its provider schemas."""

    schema_version: ContractVersion = 1
    snapshot_id: str = Field(pattern=r"^snap_[0-9a-f]{32}$")
    repository_id: str = Field(pattern=r"^repo_[0-9a-f]{32}$")
    workspace_id: str = Field(pattern=r"^ws_[0-9a-f]{32}$")
    head_sha: str | None = None
    dirty_hash: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    parser_schema_version: int = Field(default=1, ge=1)
    provider_versions: dict[str, str] = Field(default_factory=dict)


class ContextItem(ContractModel):
    """One bounded piece of repository evidence returned to an agent."""

    schema_version: ContractVersion = 1
    path: str = Field(min_length=1)
    symbol: str | None = None
    line_start: int | None = Field(default=None, ge=1)
    line_end: int | None = Field(default=None, ge=1)
    relevance_reason: str = Field(min_length=1)
    provider: str = Field(min_length=1)
    evidence: str = Field(min_length=1)
    snapshot_id: str = Field(pattern=r"^snap_[0-9a-f]{32}$")
    confidence: float = Field(ge=0.0, le=1.0)
    freshness: Freshness = Freshness.UNKNOWN

    @model_validator(mode="after")
    def validate_line_range(self) -> Self:
        if self.line_end is not None and self.line_start is None:
            raise ValueError("line_end requires line_start")
        if (
            self.line_start is not None
            and self.line_end is not None
            and self.line_end < self.line_start
        ):
            raise ValueError("line_end must be greater than or equal to line_start")
        return self


class ProviderAttempt(ContractModel):
    """Observable outcome of one provider participating in a query."""

    schema_version: ContractVersion = 1
    provider: str = Field(min_length=1)
    attempted: bool
    succeeded: bool
    latency_ms: float | None = Field(default=None, ge=0.0)
    result_count: int = Field(default=0, ge=0)
    error_category: ProviderErrorCategory | None = None
    error_detail: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def validate_outcome(self) -> Self:
        if self.succeeded and not self.attempted:
            raise ValueError("a provider cannot succeed without being attempted")
        if self.succeeded and (
            self.error_category is not None or self.error_detail is not None
        ):
            raise ValueError("a successful provider attempt cannot contain an error")
        if not self.succeeded and self.result_count:
            raise ValueError("a failed provider attempt cannot report results")
        return self


class ContextRequest(ContractModel):
    """Task-focused context query scoped to an opaque workspace identity."""

    schema_version: ContractVersion = 1
    repository_id: str = Field(pattern=r"^repo_[0-9a-f]{32}$")
    workspace_id: str = Field(pattern=r"^ws_[0-9a-f]{32}$")
    task: str = Field(min_length=1)
    limit: int = Field(default=20, ge=1, le=100)


class ContextResult(ContractModel):
    """Provider-neutral context response with explicit provenance."""

    schema_version: ContractVersion = 1
    snapshot_id: str = Field(pattern=r"^snap_[0-9a-f]{32}$")
    items: tuple[ContextItem, ...] = ()
    provider_attempts: tuple[ProviderAttempt, ...] = ()
    truncated: bool = False


class IndexRequest(ContractModel):
    """Request to index one registered workspace snapshot."""

    schema_version: ContractVersion = 1
    repository: RepositoryIdentity
    workspace: WorkspaceIdentity
    snapshot: RepositorySnapshot
    capabilities: tuple[Capability, ...] = (Capability.REPOSITORY_MAP,)


class IndexResult(ContractModel):
    """Provider output from indexing one snapshot."""

    schema_version: ContractVersion = 1
    snapshot_id: str = Field(pattern=r"^snap_[0-9a-f]{32}$")
    provider: str = Field(min_length=1)
    item_count: int = Field(default=0, ge=0)
    capabilities: tuple[Capability, ...] = ()


class IndexTask(ContractModel):
    """Persisted asynchronous indexing task state."""

    schema_version: ContractVersion = 1
    task_id: str = Field(min_length=1)
    repository_id: str = Field(pattern=r"^repo_[0-9a-f]{32}$")
    workspace_id: str = Field(pattern=r"^ws_[0-9a-f]{32}$")
    state: IndexTaskState = IndexTaskState.QUEUED
    progress: int = Field(default=0, ge=0, le=100)
    attempt: int = Field(default=1, ge=1)
    max_attempts: int = Field(default=3, ge=1)
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None
    error_category: ProviderErrorCategory | None = None
    error_detail: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def validate_attempts(self) -> Self:
        if self.attempt > self.max_attempts:
            raise ValueError("attempt cannot exceed max_attempts")
        return self
