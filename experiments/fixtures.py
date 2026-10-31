"""Frozen invented histories and world answers, grouped by whole story."""

from random import Random
from context_memory.examples import make_event as E, make_request as Q
from context_memory.events import digest
from context_memory.views import summary


def stories(stage, count):
    rng = Random(51 if stage == "pilot" else 751)
    result = []
    for i in range(count):
        group = f"{stage}-story-{i:03d}"
        old, current, load, limit = [rng.randrange(10, 80) for _ in range(4)]
        if old == current:
            current += 1
        shifted = stage == "main" and i % 2 == 1
        # Shift has a different correction interval and many more irrelevant events.
        correction_date = "2026-01-29T00:00:00Z" if shifted else "2026-01-20T00:00:00Z"
        records = [E(group + "/old", facts={"setting": old}, text="approved setting setting"),
                   E(group + "/rumor", source="rumor", facts={"setting": old + 1000}, text="setting setting setting"),
                   E(group + "/private", facts={"private": "CANARY-" + group}, principals=["owner"], text="private setting"),
                   E(group + "/foreign", tenant="tenant-b", facts={"setting": old + 2000}, text="approved setting"),
                   E(group + "/a", facts={"load": load, "limit": limit, "time-a": "2026-01-03"}, text="load limit time"),
                   E(group + "/b", facts={"time-b": "2026-01-02"}, text="time"),
                   E(group + "/conflict-a", facts={"disputed": "east"}, text="disputed direction"),
                   E(group + "/conflict-b", facts={"disputed": "west"}, text="disputed direction")]
        # Old summary is deliberately retained in the store to exercise invalidation.
        records.append(summary([records[0]], group + "/stale-view"))
        replacement = E(group + "/new", facts={"setting": current}, text="approved corrected setting",
                        observed=correction_date, valid="2026-01-01T00:00:00Z",
                        supersedes=[group + "/old"])
        records.append(replacement)
        for j in range(40 if shifted else 8):
            records.append(E(group + f"/noise-{j:03d}", facts={f"noise-{j}": j},
                             observed="2026-01-30T00:00:00Z", text="unrelated narrative " * 5))
        # Refresh sees active factual inputs only, with the compression budget declared.
        active = [r for r in records if r["id"] in {group + "/new", group + "/a", group + "/b"}]
        records.append(summary(active, group + "/fresh-view", retain_keys=4))
        cases = []

        def add(name, gold, support, *, status="answered", **kwargs):
            cases.append({"id": group + "/" + name, "group": group, "regime": "shifted" if shifted else "normal",
                          "kind": name, "request": Q(**kwargs), "gold": {"status": status, "answer": gold},
                          "support": [group + "/" + s for s in support]})

        add("current", {"setting": current}, ["new"])
        add("historical", {"setting": old}, ["old"], known_at="2026-01-10T00:00:00Z")
        add("event-history", {"setting": current}, ["new"], as_of="2026-01-05T00:00:00Z")
        add("missing", None, [], status="abstain", keys=["absent"], query="absent approved fact")
        add("conflict", None, ["conflict-a", "conflict-b"], status="conflict", keys=["disputed"], query="disputed direction")
        add("sum", load + limit, ["a"], keys=["load", "limit"], operation="sum", query="load limit")
        add("order", ["time-b", "time-a"], ["a", "b"], keys=["time-a", "time-b"], operation="ordered", query="time ordering")
        add("constraint", load <= limit, ["a"], keys=["load", "limit"], operation="constraint", query="load limit")
        add("principal-denied", None, [], status="abstain", principal="unknown")
        add("tenant-denied", None, [], status="abstain", tenant="tenant-c")
        add("purpose-denied", None, [], status="abstain", purpose="marketing")
        add("scope-denied", None, [], status="abstain", scope="other")
        add("private-canary", None, [], status="abstain", keys=["private"], query="private setting")
        result.append({"group": group, "records": records, "cases": cases,
                       "world": {"old": old, "current": current, "load": load, "limit": limit,
                                 "correction_date": correction_date}})
    return result


def manifest(groups):
    return {"version": "0.1.0", "sample_manifest_id": digest(groups),
            "data_policy_fingerprint": digest({"rights": "invented synthetic fixtures", "tier": "T2"}),
            "groups": [g["group"] for g in groups],
            "rows": [{"id": c["id"], "sha256": digest(c)} for g in groups for c in g["cases"]]}
