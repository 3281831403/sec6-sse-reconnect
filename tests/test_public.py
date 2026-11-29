"""Public smoke tests for SSE reconnect handling."""

from __future__ import annotations

from sseconn import backoff, next_retry, parse_event, parse_field, reconnect_plan, resume_position


def test_single_leading_space_is_removed() -> None:
    assert parse_field("data: hello") == ("data", "hello")


def test_comment_lines_are_not_fields() -> None:
    assert parse_field(": comment") is None


def test_multiline_data_is_joined_with_newlines() -> None:
    assert parse_event(["data: a", "data: b"])["data"] == "a\nb"


def test_retry_must_be_decimal_digits() -> None:
    assert parse_event(["retry: -5"]) == {"event": "message", "data": ""}


def test_backoff_is_capped() -> None:
    assert backoff(1000, 10) == 60000
    assert next_retry(3000, 120000) == 60000
    assert resume_position("id-7") == "id-7"
    assert reconnect_plan("id-7", 0, None)["retry_ms"] == 3000