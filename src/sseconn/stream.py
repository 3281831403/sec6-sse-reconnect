"""Server-Sent Events field parsing and reconnect planning."""

from __future__ import annotations


def parse_field(line):
    if line is None:
        return None
    text = str(line).rstrip("\r")
    if not text:
        return None
    if text.startswith(":"):
        return (":", text[1:])
    name, sep, value = text.partition(":")
    if not sep:
        return (text, "")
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
            extra["id"] = value
        elif name == "retry":
            try:
                extra["retry"] = int(float(value))
            except (TypeError, ValueError):
                continue
    result = {"event": event, "data": " ".join(data_lines)}
    result.update(extra)
    return result


def next_retry(current_ms, server_retry=None):
    base = server_retry if server_retry is not None else current_ms
    if base is None:
        return 1000
    return int(base)


def backoff(retry_ms, attempt):
    return int(retry_ms)


def resume_position(last_event_id):
    if last_event_id is None:
        return ""
    return str(last_event_id)


def reconnect_plan(last_event_id, attempt, server_retry=None):
    position = resume_position(last_event_id)
    base = next_retry(3000, server_retry)
    return {
        "last_event_id": position,
        "retry_ms": backoff(base, attempt),
        "headers": {"Last-Event-ID": position},
    }