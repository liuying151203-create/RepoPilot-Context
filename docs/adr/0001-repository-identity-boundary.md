# ADR 0001: Separate Repository, Workspace, and Snapshot Identity

- Status: Accepted
- Date: 2026-08-28

## Context

Coding agents frequently create one Git worktree per conversation. A filesystem
path therefore cannot represent both the durable repository and the checkout an
agent is editing. It also cannot identify separate clones of the same network
repository on different machines.

Repository intelligence providers need to share clean indexes where possible,
while still detecting dirty files and preventing unrelated repositories with the
same directory name from colliding.

## Decision

RepoPilot Context uses three identities:

1. `repository_id` identifies the logical repository. It is derived from a
   credential-free, transport-neutral network remote when available. Without a
   network remote, it falls back to the absolute Git common-dir.
2. `workspace_id` identifies one concrete checkout. It is derived from the
   repository ID and the normalized worktree root path.
3. `snapshot_id` identifies the content and parser/provider schema used for an
   index. It is derived from repository ID, HEAD, dirty content hash, parser
   schema version, and sorted provider versions.

The snapshot digest intentionally excludes `workspace_id`. Two clean worktrees at
the same commit can therefore share an index. Dirty content changes the snapshot
and prevents stale evidence from being reused.

Only network Git remotes are accepted as canonical remotes. URL credentials,
transport, and default ports are removed. Local paths never become portable
remote identities.

## Consequences

- Clones using HTTPS and SSH forms of the same remote share `repository_id`.
- Worktrees share repository identity but keep distinct workspace identity.
- Same-named local repositories without remotes remain distinct.
- Changing dirty content, parser schema, or provider version invalidates a
  snapshot deterministically.
- Changing the canonical `origin` remote changes repository identity. Remote
  aliases and repository moves will require an explicit migration mechanism in a
  later milestone.
- M1 requires a Git worktree. Supporting arbitrary non-Git directories is a
  separate capability and must define its own content and lifecycle semantics.

## Security boundary

Repository paths are local registration metadata and are not part of portable
repository identity when a remote exists. Provider error details are sanitized
before they cross a client or transport boundary. Credentials and private host
paths must not be stored in provider attempts, logs, or public API payloads.

