"""Write domain interchange schemas. Semantic validation remains in events.py."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = {"type": "string", "minLength": 1}
STRINGS = {"type": "array", "items": TEXT, "minItems": 1}
IDS = {"type": "array", "items": TEXT, "uniqueItems": True}
DATE = {"type": "string", "format": "date-time"}


def obj(name, properties):
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": "urn:ai05:" + name + ":0.1.0",
            "type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


EVENT = obj("MemoryEvent", {
    **{k: TEXT for k in ["id", "source", "source_version", "tenant"]},
    **{k: STRINGS for k in ["principals", "scopes", "purposes"]},
    **{k: DATE for k in ["event_at", "published_at", "valid_from", "observed_at"]},
    "valid_to": {"anyOf": [DATE, {"type": "null"}]}, "parents": IDS, "supersedes": IDS,
    "kind": {"enum": ["source", "summary", "chunk"]},
    "facts": {"type": "object", "additionalProperties": {"type": ["string", "number", "boolean"]}},
    "text": {"type": "string"}, "content_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"}})
REQUEST = obj("MemoryRequest", {
    **{k: TEXT for k in ["tenant", "principal", "scope", "purpose", "query"]}, "as_of": DATE, "known_at": DATE,
    "keys": STRINGS, "operation": {"enum": ["lookup", "sum", "ordered", "constraint"]},
    "strategy": {"enum": ["recent", "full", "summary", "lexical", "structured"]},
    **{k: {"type": "integer", "minimum": 0} for k in ["max_tokens", "max_bytes", "max_latency_ms"]}})
BUNDLE = obj("ContextBundle", {"version": {"const": "0.1.0"},
    **{k: TEXT for k in ["snapshot_id", "policy_version", "request_sha256"]},
    "epoch": {"type": "integer", "minimum": 0}, "items": {"type": "array", "items": EVENT},
    "conflicts": IDS, "excluded": {"type": "object", "additionalProperties": {"type": "integer", "minimum": 0}},
    **{k: {"type": "integer", "minimum": 0} for k in ["context_bytes", "token_estimate"]},
    "actual_reader_tokens": {"type": "null"}, "query_latency_ms": {"type": "number", "minimum": 0},
    "status": {"enum": ["evidence", "abstain"]}})
PORTABLE = obj("PortableState", {"version": {"const": "0.1.0"},
    "policy": {"type": "object", "additionalProperties": {"type": "integer"}},
    "records": {"type": "array", "items": EVENT}, "tombstones": {"const": []},
    "scope": {"type": "object", "properties": {k: TEXT for k in ["tenant", "principal", "scope", "purpose"]},
              "required": ["tenant", "principal", "scope", "purpose"], "additionalProperties": False}})
SCHEMAS = {"MemoryEvent": EVENT, "MemoryRequest": REQUEST, "ContextBundle": BUNDLE, "PortableState": PORTABLE}

if __name__ == "__main__":
    (ROOT / "schemas").mkdir(exist_ok=True)
    for name, value in SCHEMAS.items():
        (ROOT / "schemas" / (name + ".schema.json")).write_text(json.dumps(value, indent=2) + "\n")
