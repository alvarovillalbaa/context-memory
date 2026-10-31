"""Strict event and request contracts with timezone-aware time comparisons."""

from datetime import datetime
import hashlib
import json
import math
import re


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode()


def digest(value):
    return hashlib.sha256(encoded(value)).hexdigest()


def time(value):
    if not isinstance(value, str):
        raise ValueError("time must be an ISO-8601 string")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("time requires a timezone")
    return parsed


def strings(value):
    return isinstance(value, list) and bool(value) and all(isinstance(x, str) and x for x in value)


def event(record):
    required = {"id", "source", "source_version", "tenant", "principals", "scopes", "purposes",
                "event_at", "published_at", "valid_from", "valid_to", "observed_at", "parents",
                "supersedes", "kind", "facts", "text", "content_sha256"}
    if not isinstance(record, dict) or set(record) != required:
        raise ValueError("event fields differ from v0.1.0 contract")
    for key in ["id", "source", "source_version", "tenant"]:
        if not isinstance(record[key], str) or not record[key]:
            raise ValueError("missing event identity")
    if record["kind"] not in ["source", "summary", "chunk"]:
        raise ValueError("unknown event kind")
    if any(not strings(record[k]) for k in ["principals", "scopes", "purposes"]):
        raise ValueError("access lists must be nonempty strings")
    for key in ["event_at", "published_at", "valid_from", "observed_at"]:
        time(record[key])
    if time(record["published_at"]) > time(record["observed_at"]):
        raise ValueError("cannot observe unpublished source")
    if record["valid_to"] is not None and time(record["valid_to"]) <= time(record["valid_from"]):
        raise ValueError("empty validity interval")
    for key in ["parents", "supersedes"]:
        if not isinstance(record[key], list) or any(not isinstance(x, str) or not x for x in record[key]):
            raise ValueError("lineage must contain IDs")
        if len(set(record[key])) != len(record[key]) or record["id"] in record[key]:
            raise ValueError("invalid lineage")
    if record["kind"] != "source" and not record["parents"]:
        raise ValueError("derived records need parents")
    if record["kind"] == "source" and record["parents"]:
        raise ValueError("source cannot be a derived record")
    if not isinstance(record["text"], str) or not isinstance(record["facts"], dict):
        raise ValueError("invalid content")
    for key, value in record["facts"].items():
        if not isinstance(key, str) or not key or type(value) not in [str, int, float, bool]:
            raise ValueError("facts must be scalar")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("non-finite fact")
    if record["content_sha256"] != digest({"text": record["text"], "facts": record["facts"]}):
        raise ValueError("content hash mismatch")
    encoded(record)


def request(req):
    required = {"tenant", "principal", "scope", "purpose", "as_of", "known_at", "query",
                "keys", "operation", "strategy", "max_tokens", "max_bytes", "max_latency_ms"}
    if not isinstance(req, dict) or set(req) != required:
        raise ValueError("request fields differ from v0.1.0 contract")
    for key in ["tenant", "principal", "scope", "purpose", "query"]:
        if not isinstance(req[key], str) or not req[key]:
            raise ValueError("missing query identity or scope")
    time(req["as_of"]); time(req["known_at"])
    if not strings(req["keys"]):
        raise ValueError("query keys required")
    if req["strategy"] not in ["recent", "full", "summary", "lexical", "structured"]:
        raise ValueError("unknown retrieval strategy")
    if req["operation"] not in ["lookup", "sum", "ordered", "constraint"]:
        raise ValueError("unknown reader operation")
    for key in ["max_tokens", "max_bytes", "max_latency_ms"]:
        if type(req[key]) is not int or req[key] < 0:
            raise ValueError("budgets must be nonnegative integers")


def tokens(text):
    return set(re.findall(r"\w+", text.casefold()))
