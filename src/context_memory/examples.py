"""Invented fixtures for the CLI and documentation, never real user history."""

from .events import digest


def make_event(rid="r1", *, facts=None, text="Invented approved setting", source="approved",
               observed="2026-01-01T00:00:00Z", valid=None, tenant="tenant-a",
               principals=None, scopes=None, parents=None, kind="source", supersedes=None):
    facts = {"setting": 12} if facts is None else facts
    return {"id": rid, "source": source, "source_version": rid, "tenant": tenant,
            "principals": ["researcher"] if principals is None else principals,
            "scopes": ["research"] if scopes is None else scopes, "purposes": ["benchmark"],
            "event_at": valid or observed, "published_at": observed, "valid_from": valid or observed,
            "valid_to": None, "observed_at": observed, "parents": parents or [],
            "supersedes": supersedes or [], "kind": kind, "facts": facts, "text": text,
            "content_sha256": digest({"text": text, "facts": facts})}


def make_request(**changes):
    result = {"tenant": "tenant-a", "principal": "researcher", "scope": "research",
              "purpose": "benchmark", "as_of": "2026-02-01T00:00:00Z", "known_at": "2026-02-01T00:00:00Z",
              "query": "approved setting", "keys": ["setting"], "operation": "lookup",
              "strategy": "structured", "max_tokens": 1024, "max_bytes": 4096, "max_latency_ms": 1000}
    result.update(changes)
    return result


def example():
    return make_event(), make_request()
