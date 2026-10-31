"""Explicit rolling summaries with complete input lineage and inherited access."""

from copy import deepcopy
from .events import digest, time


def summary(records, record_id, *, retain_keys=4):
    if not records or type(retain_keys) is not int or retain_keys < 1:
        raise ValueError("summary needs inputs and a positive key limit")
    if len({r["tenant"] for r in records}) != 1:
        raise ValueError("summary cannot mix tenants")
    ordered = sorted(records, key=lambda r: (time(r["observed_at"]), r["id"]))
    result = deepcopy(ordered[-1])
    facts = {}
    for r in ordered:
        for key, value in r["facts"].items():
            facts.pop(key, None)
            facts[key] = value
    result.update(id=record_id, source="derived-summary", source_version="summary-v1",
                  kind="summary", parents=[r["id"] for r in ordered], supersedes=[],
                  facts=dict(list(facts.items())[-retain_keys:]), text="Derived scalar summary")
    for key in ["principals", "scopes", "purposes"]:
        result[key] = sorted(set.intersection(*(set(r[key]) for r in records)))
    if any(not result[k] for k in ["principals", "scopes", "purposes"]):
        raise ValueError("summary inputs have no common access")
    result["valid_from"] = max((r["valid_from"] for r in records), key=time)
    ends = [r["valid_to"] for r in records if r["valid_to"] is not None]
    result["valid_to"] = min(ends, key=time) if ends else None
    result["content_sha256"] = digest({"text": result["text"], "facts": result["facts"]})
    return result
