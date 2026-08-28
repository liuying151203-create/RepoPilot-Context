from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from repopilot_context.contracts import (
    ContextItem,
    Freshness,
    ProviderAttempt,
    ProviderErrorCategory,
)

GOLDEN_DIR = Path(__file__).parent / "golden"


def test_context_item_matches_versioned_golden_contract() -> None:
    item = ContextItem(
        path="src/repopilot_context/identity.py",
        symbol="resolve_repository_identity",
        line_start=12,
        line_end=42,
        relevance_reason="Matches repository identity",
        provider="local",
        evidence="Defines the repository identity resolver",
        snapshot_id="snap_0123456789abcdef0123456789abcdef",
        confidence=0.9,
        freshness=Freshness.CURRENT,
    )
    expected = json.loads(
        (GOLDEN_DIR / "context_item_v1.json").read_text(encoding="utf-8")
    )

    assert json.loads(item.to_canonical_json()) == expected
    assert item.to_canonical_json() == json.dumps(
        expected,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )
    assert ContextItem.model_validate_json(item.to_canonical_json()) == item


def test_contracts_reject_unknown_fields() -> None:
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        ContextItem.model_validate(
            {
                "path": "app.py",
                "relevance_reason": "Task match",
                "provider": "local",
                "evidence": "File name match",
                "snapshot_id": "snap_0123456789abcdef0123456789abcdef",
                "confidence": 0.5,
                "unexpected": True,
            }
        )


def test_context_item_rejects_invalid_line_range() -> None:
    with pytest.raises(ValidationError, match="line_end must be greater"):
        ContextItem(
            path="app.py",
            line_start=20,
            line_end=10,
            relevance_reason="Task match",
            provider="local",
            evidence="Symbol match",
            snapshot_id="snap_0123456789abcdef0123456789abcdef",
            confidence=0.5,
        )


def test_provider_attempt_cannot_hide_failed_results() -> None:
    with pytest.raises(ValidationError, match="failed provider attempt"):
        ProviderAttempt(
            provider="sourcebot",
            attempted=True,
            succeeded=False,
            result_count=3,
            error_category=ProviderErrorCategory.TIMEOUT,
        )
