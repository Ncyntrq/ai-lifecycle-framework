"""Strict byte scanning with field-bound, independently known JSON provenance.

Never supply a public template copied from the output being inspected. Unknown
fields, changed values, malformed/duplicate-key JSON and unstructured streams
receive the original strict substring scan. Complete URLs have no exemptions.
"""
import json


REDACTION = b"[REDACTED: SECRET OUTPUT; RUN INVALID]"


def public_json_spans(raw, template):
    """Return byte spans of exact canonical JSON strings matching the template."""
    if template is None:
        return []
    # All harness JSON emitters use ensure_ascii=True; other encodings fail closed.
    try:
        source = raw.decode("ascii")
        spans = []
        decoder = json.JSONDecoder()

        def space(pos):
            while pos < len(source) and source[pos] in " \t\r\n":
                pos += 1
            return pos

        def string(pos, expected):
            value, end = decoder.raw_decode(source, pos)
            if not isinstance(value, str):
                raise ValueError("Expected string")
            if (isinstance(expected, str) and value == expected
                    and source[pos:end] == json.dumps(expected, ensure_ascii=True)):
                spans.append((pos + 1, end - 1))
            return value, end

        def walk(pos, expected):
            pos = space(pos)
            if source[pos] == '"':
                return string(pos, expected)[1]
            if source[pos] == "{":
                pos = space(pos + 1)
                seen = set()
                while source[pos] != "}":
                    key, end = decoder.raw_decode(source, pos)
                    if not isinstance(key, str) or key in seen:
                        raise ValueError("Invalid or duplicate key")
                    seen.add(key)
                    known = isinstance(expected, dict) and key in expected
                    string(pos, key if known else None)
                    pos = space(end)
                    if source[pos] != ":":
                        raise ValueError("Missing colon")
                    pos = space(walk(pos + 1, expected[key] if known else None))
                    if source[pos] == "}":
                        break
                    if source[pos] != ",":
                        raise ValueError("Missing comma")
                    pos = space(pos + 1)
                    if source[pos] == "}":
                        raise ValueError("Trailing comma")
                return pos + 1
            if source[pos] == "[":
                pos = space(pos + 1)
                index = 0
                while source[pos] != "]":
                    item = expected[index] if isinstance(expected, list) and index < len(expected) else None
                    pos = space(walk(pos, item))
                    index += 1
                    if source[pos] == "]":
                        break
                    if source[pos] != ",":
                        raise ValueError("Missing comma")
                    pos = space(pos + 1)
                    if source[pos] == "]":
                        raise ValueError("Trailing comma")
                return pos + 1
            value, end = decoder.raw_decode(source, pos)
            if isinstance(value, (str, dict, list)):
                raise ValueError("Unexpected structure")
            return end

        if space(walk(0, template)) != len(source):
            raise ValueError("Trailing data")
        return spans
    except (ValueError, IndexError, UnicodeError, RecursionError):
        return []


def redact_secret_bytes(raw, secrets, urls=(), public=None, extra_spans=()):
    """Return (stored bytes, violation); scan every occurrence before replacing.

    Only a substring strictly shorter than an independently known public JSON
    token may be a collision. A whole-token secret and every URL remain blocked.
    No word-boundary heuristic or global public-word allowlist is used.
    """
    # Extra spans come only from RunnerProvenance's supported stream/schema
    # locations, with independent pre-credential values. Never arbitrary output.
    spans = public_json_spans(raw, public) + list(extra_spans)
    urls = set(urls)
    forbidden = []
    for secret in set(secrets) | urls:
        if not secret:
            continue
        start = 0
        while True:
            start = raw.find(secret, start)
            if start < 0:
                break
            end = start + len(secret)
            collision = secret not in urls and any(
                left <= start and end <= right and len(secret) < right - left
                for left, right in spans
            )
            if not collision:
                forbidden.append((start, end))
            start += 1
    merged = []
    for start, end in sorted(forbidden):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    stored = raw
    for start, end in reversed(merged):
        stored = stored[:start] + REDACTION + stored[end:]
    return stored, bool(merged)
