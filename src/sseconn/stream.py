"""Server-Sent Events field parsing and reconnect planning."""

from __future__ import annotations

MIN_RETRY_MS = 100
MAX_RETRY_MS = 60000
DEFAULT_RETRY_MS = 3000


def parse_field(line):
    if line is None:
        return None
    text = str(line)
    if text.endswith("\r"):
        text = text[:-1]
    if not text:
        return None
    if text.startswith(":"):
        return None
    name, sep, value = text.partition(":")
    if not sep:
        return (text, "")
    if value.startswith(" "):
        value = value[1:]
    return (name, value)


def parse_event(lines):
    event = "message"
    data_lines = []
    extra = {}
    for line in lines or []:
        field = parse_field(line)
        if field is None:
            continue
        name, value = field
        if name == "data":
            data_lines.append(value)
        elif name == "event":
            event = value or "message"
        elif name == "id":
            if "\x00" not in value:
                extra["id"] = value
        elif name == "retry":
            if value and all(ch in "0123456789" for ch in value):
                extra["retry"] = int(value)
    result = {"event": event, "data": "\n".join(data_lines)}
    result.update(extra)
    return result


def _clamp_retry(value):
    return max(MIN_RETRY_MS, min(MAX_RETRY_MS, int(value)))


def next_retry(current_ms, server_retry=None):
    base = server_retry if server_retry is not None else current_ms
    if base is None:
        base = DEFAULT_RETRY_MS
    return _clamp_retry(base)


def backoff(retry_ms, attempt):
    n = max(int(attempt), 0)
    wait = int(retry_ms) * (2 ** n)
    return _clamp_retry(wait)


def resume_position(last_event_id):
    if last_event_id is None:
        return ""
    text = str(last_event_id)
    if not text:
        return ""
    if "\x00" in text or "\n" in text or "\r" in text:
        return ""
    return text


def reconnect_plan(last_event_id, attempt, server_retry=None):
    position = resume_position(last_event_id)
    base = next_retry(DEFAULT_RETRY_MS, server_retry)
    headers = {}
    if position:
        headers["Last-Event-ID"] = position
    return {
        "last_event_id": position,
        "retry_ms": backoff(base, attempt),
        "headers": headers,
    }
