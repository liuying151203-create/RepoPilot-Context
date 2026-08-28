from repopilot_context.redaction import sanitize_error_detail


def test_error_detail_redacts_credentials_and_private_paths() -> None:
    detail = (
        "request https://token-123@example.com failed "
        "Authorization=abc123 Bearer secret.jwt.token "
        r"at C:\Users\Admin\repo and /home/liuying/project/config.json"
    )

    sanitized = sanitize_error_detail(detail)

    assert sanitized is not None
    assert "token-123" not in sanitized
    assert "abc123" not in sanitized
    assert "secret.jwt.token" not in sanitized
    assert "Admin" not in sanitized
    assert "liuying" not in sanitized
    assert sanitized.count("<redacted>") == 3
    assert sanitized.count("<path>") == 2


def test_error_detail_is_bounded() -> None:
    assert sanitize_error_detail("x" * 20, max_length=8) == "xxxxxxx…"
