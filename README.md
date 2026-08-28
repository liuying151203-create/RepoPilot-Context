# RepoPilot Context

RepoPilot Context is the agent-neutral repository intelligence service extracted
from RepoPilot-Agent. It provides stable repository identity, indexing lifecycle,
code retrieval, dependency and impact evidence, and durable project context to
multiple coding-agent harnesses.

## Boundaries

- The core service does not import OpenHands, OpenCode, Pi, or SWE-agent.
- Harness integrations are thin clients or adapters.
- The service returns repository evidence; it does not edit code or execute
  arbitrary shell commands for an agent.
- Local indexing is the deterministic baseline. Sourcebot and Potpie are optional
  providers behind the same contract.

## Planned first milestone

1. Define versioned repository, workspace, snapshot, and context contracts.
2. Add repository identity and provider contract tests.
3. Extract the local provider behind in-process and HTTP clients.
4. Integrate RepoPilot-Agent through a thin OpenHands adapter.

The detailed migration plan currently lives in
`RepoPilot-Agent/docs/EXTRACTION_PLAN.md`.

## Development

The project uses Python 3.12+, `uv`, Ruff, Pyright, pytest, and pre-commit.

```bash
make build
make lint
make test
```

Development is intentionally staged. The first milestone contains only stable
contracts and repository identity; external providers and agent-harness adapters
are added after those deterministic foundations are tested.

## Identity flow

```text
Git workspace
  ├─ canonical remote ────────────────> repository_id
  ├─ repository_id + worktree path ───> workspace_id
  └─ repository_id + HEAD + dirty hash
       + parser/provider versions ─────> snapshot_id
```

This separation lets conversations share repository knowledge without treating
their writable worktrees as the same workspace. See
[`docs/adr/0001-repository-identity-boundary.md`](docs/adr/0001-repository-identity-boundary.md)
for the decision and trade-offs.
