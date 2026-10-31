"""Temporal selection, derived lineage and completion barriers for local memory."""

from collections import Counter
from copy import deepcopy
from time import perf_counter
from .events import digest, encoded, event, request, time, tokens
from .storage import InMemoryStorage


def authorized(record, req):
    return (record["tenant"] == req["tenant"] and req["principal"] in record["principals"]
            and req["scope"] in record["scopes"] and req["purpose"] in record["purposes"])


def visible(record, req):
    return (time(record["observed_at"]) <= time(req["known_at"])
            and time(record["published_at"]) <= time(req["known_at"])
            and time(record["valid_from"]) <= time(req["as_of"])
            and (record["valid_to"] is None or time(req["as_of"]) < time(record["valid_to"])))


class Memory:
    def __init__(self, storage=None, source_priority=None):
        self.storage = storage or InMemoryStorage()
        self.priority = dict(source_priority or {})
        if any(not isinstance(k, str) or type(v) is not int for k, v in self.priority.items()):
            raise ValueError("source priority must map source names to integers")
        self.policy_version = digest({"version": "0.1.0", "source_priority": self.priority})

    def _add(self, state, records):
        for incoming in records:
            r = deepcopy(incoming)
            event(r)
            if r["id"] in state["records"] or r["id"] in state["tombstones"]:
                raise ValueError("record ID is immutable and cannot be resurrected")
            for parent_id in r["parents"] + r["supersedes"]:
                if parent_id not in state["records"]:
                    raise ValueError("lineage parent absent")
                parent = state["records"][parent_id]
                if r["tenant"] != parent["tenant"] or any(
                    not set(r[k]) <= set(parent[k]) for k in ["principals", "scopes", "purposes"]
                ):
                    raise ValueError("derivation/correction cannot broaden access")
                if time(r["observed_at"]) < time(parent["observed_at"]):
                    raise ValueError("derived/corrected record predates parent")
                if r["supersedes"] and (r["source"] != parent["source"] or r["kind"] != "source"):
                    raise ValueError("correction must retain source authority")
            state["records"][r["id"]] = r
        self._changed(state)

    def _changed(self, state):
        state["epoch"] += 1
        state["cache"].clear()
        state["jobs"].clear()
        state["index"] = {}
        for rid, r in state["records"].items():
            for term in tokens(r["text"] + " " + " ".join(r["facts"])):
                state["index"].setdefault(term, []).append(rid)

    def ingest(self, records):
        with self.storage.transaction() as state:
            self._add(state, records)
            return {"ingested": len(records), "epoch": state["epoch"]}

    def correct(self, record_id, replacement):
        if replacement.get("supersedes") != [record_id]:
            raise ValueError("replacement must explicitly supersede target")
        return self.ingest([replacement])

    def _eligible(self, state, req, *, temporal=True, access=True):
        # Parent eligibility is recursively required even for a less restricted child.
        accepted, reasons, memo = {}, Counter(), {}

        def eligible(rid):
            if rid in memo:
                return memo[rid]
            r = state["records"].get(rid)
            if r is None:
                return False
            if access and not authorized(r, req):
                memo[rid] = False
                return False
            if temporal and not visible(r, req):
                memo[rid] = False
                return False
            if any(not eligible(p) for p in r["parents"]):
                memo[rid] = False
                return False
            memo[rid] = True
            return True

        for rid, r in state["records"].items():
            if eligible(rid):
                accepted[rid] = r
            else:
                reasons["ineligible"] += 1
        if temporal:
            superseded = {p for r in accepted.values() for p in r["supersedes"]}
            # A summary of a superseded assertion must not resurrect it.
            changed = True
            while changed:
                more = {rid for rid, r in accepted.items() if set(r["parents"]) & superseded}
                changed = not more <= superseded
                superseded |= more
            for rid in superseded:
                if rid in accepted:
                    del accepted[rid]
                    reasons["superseded"] += 1
        return accepted, reasons

    def _authority(self, r, records):
        if r["parents"]:
            # Summaries cannot promote themselves above their least authoritative input.
            return min(self._authority(records[p], records) for p in r["parents"])
        return self.priority.get(r["source"], 0)

    def _build(self, state, req, *, ablation=None):
        started = perf_counter()
        eligible, excluded = self._eligible(state, req, temporal=ablation != "temporal",
                                            access=ablation != "authorization")
        records = list(eligible.values())
        strategy = req["strategy"]
        if strategy == "summary":
            records = [r for r in records if r["kind"] == "summary"]
        else:
            records = [r for r in records if r["kind"] == "source"]
        query_terms = tokens(req["query"])
        if strategy == "structured":
            records = [r for r in records if set(r["facts"]) & set(req["keys"])]
            if ablation != "priority":
                top = {k: max((self._authority(r, state["records"]) for r in records if k in r["facts"]),
                              default=-10**9) for k in req["keys"]}
                records = [r for r in records if any(k in r["facts"] and
                           self._authority(r, state["records"]) == top[k] for k in req["keys"])]
        if strategy in ["recent", "summary"]:
            records.sort(key=lambda r: (time(r["observed_at"]), r["id"]), reverse=True)
        elif strategy == "full":
            records.sort(key=lambda r: (time(r["observed_at"]), r["id"]))
        elif ablation == "reranking":
            records.sort(key=lambda r: r["id"])
        else:
            records.sort(key=lambda r: (-len(tokens(r["text"] + " " + " ".join(r["facts"])) & query_terms),
                                       -time(r["observed_at"]).timestamp(), r["id"]))
        chosen, size = [], 0
        for r in records:
            if (perf_counter() - started) * 1000 >= req["max_latency_ms"]:
                excluded["latency_budget"] += len(records) - len(chosen)
                chosen, size = [], 0
                break
            item = deepcopy(r)
            # Budget the actual serialized evidence, including provenance and lineage.
            item_size = len(encoded(item)) + (1 if chosen else 2)
            if size + item_size > min(req["max_bytes"], req["max_tokens"] * 4):
                excluded["context_budget"] += 1
                continue
            chosen.append(item)
            size += item_size
        values = {k: {encoded(r["facts"][k]) for r in chosen if k in r["facts"]} for k in req["keys"]}
        conflicts = [k for k, v in values.items() if len(v) > 1]
        snapshot = digest({"epoch": state["epoch"], "policy": self.policy_version,
                           "records": state["records"]})
        return {"version": "0.1.0", "snapshot_id": snapshot, "epoch": state["epoch"],
                "policy_version": self.policy_version, "request_sha256": digest(req),
                "items": chosen, "conflicts": conflicts, "excluded": dict(excluded),
                "context_bytes": len(encoded(chosen)) if chosen else 0,
                "token_estimate": (len(encoded(chosen)) + 3) // 4 if chosen else 0,
                "actual_reader_tokens": None, "query_latency_ms": (perf_counter() - started) * 1000,
                "status": "evidence" if chosen else "abstain"}

    def query(self, req):
        request(req)
        with self.storage.transaction() as state:
            bundle = self._build(state, req)
            state["cache"][digest(req)] = {"ids": [r["id"] for r in bundle["items"]],
                                          "epoch": state["epoch"]}
            return bundle

    def prepare(self, req):
        """Create an opaque pending ticket; no evidence is released before finish()."""
        request(req)
        with self.storage.transaction() as state:
            ticket = digest({"request": req, "epoch": state["epoch"], "policy": self.policy_version})
            # Persist only identity digest, not arbitrary query text or content.
            state["jobs"][ticket] = digest(req)
            return ticket

    def finish(self, ticket, req):
        request(req)
        with self.storage.transaction() as state:
            if state["jobs"].get(ticket) != digest(req):
                raise ValueError("pending query invalidated or request mismatch; restart query")
            del state["jobs"][ticket]
            return self._build(state, req)

    def invalidate(self, scope, *, delete=False):
        """Trusted local administrative operation, explicit tenant and scope required."""
        if set(scope) != {"tenant", "scope"} or any(not isinstance(x, str) or not x for x in scope.values()):
            raise ValueError("lifecycle operation requires exact tenant/scope")
        with self.storage.transaction() as state:
            removed = {rid for rid, r in state["records"].items()
                       if r["tenant"] == scope["tenant"] and scope["scope"] in r["scopes"]}
            # Corrections also derive from their target for deletion purposes.
            while True:
                extended = removed | {rid for rid, r in state["records"].items()
                                      if set(r["parents"] + r["supersedes"]) & removed}
                if extended == removed:
                    break
                removed = extended
            for rid in removed:
                del state["records"][rid]
            state["tombstones"] = sorted(set(state["tombstones"]) | removed)
            self._changed(state)
            # Revocation conservatively purges too; no retention of revoked plaintext.
            return {"operation": "delete" if delete else "revoke", "removed_count": len(removed),
                    "completion_epoch": state["epoch"], "managed_plaintext_removed": True,
                    "physical_media_erasure": False, "external_copies_covered": False}

    def revoke(self, scope):
        return self.invalidate(scope)

    def delete(self, scope):
        return self.invalidate(scope, delete=True)

    def export(self, req):
        request(req)
        with self.storage.transaction() as state:
            # Export authorized historical lineage, including superseded source records.
            def include(rid):
                r = state["records"][rid]
                if not authorized(r, req) or time(r["observed_at"]) > time(req["known_at"]):
                    return False
                return all(include(p) for p in r["parents"] + r["supersedes"])
            records = [deepcopy(r) for rid, r in state["records"].items() if include(rid)]
            return {"version": "0.1.0", "policy": self.priority, "records": records,
                    "tombstones": [], "scope": {k: req[k] for k in ["tenant", "principal", "scope", "purpose"]}}

    def import_state(self, payload):
        if set(payload) != {"version", "policy", "records", "tombstones", "scope"} or payload["version"] != "0.1.0":
            raise ValueError("unsupported portable state")
        if payload["policy"] != self.priority or payload["tombstones"] != []:
            raise ValueError("policy mismatch or unsupported tombstone export")
        scope = payload["scope"]
        if set(scope) != {"tenant", "principal", "scope", "purpose"}:
            raise ValueError("invalid export scope")
        if any(not authorized(r, scope) for r in payload["records"]):
            raise ValueError("export contains out-of-scope record")
        with self.storage.transaction() as state:
            # Stable topological import accepts arbitrary record order and rejects cycles.
            pending = deepcopy(payload["records"])
            while pending:
                ready = [r for r in pending if all(p in state["records"] for p in r["parents"] + r["supersedes"])]
                if not ready:
                    raise ValueError("cyclic or missing lineage")
                self._add(state, ready)
                pending = [r for r in pending if r not in ready]
            return {"imported": len(payload["records"])}

    def footprint(self):
        with self.storage.transaction() as state:
            return {"stored_bytes": len(encoded(state)), "record_count": len(state["records"]),
                    "index_terms": len(state["index"]), "cached_queries": len(state["cache"]),
                    "pending_jobs": len(state["jobs"]), "epoch": state["epoch"]}


def read(bundle, req):
    """Fixed local reader v1: explicit fact values only; no instruction execution."""
    if bundle["conflicts"]:
        return {"status": "conflict", "answer": None}
    values = {}
    for r in bundle["items"]:
        for k in req["keys"]:
            if k in r["facts"]:
                values[k] = r["facts"][k]
    if set(values) != set(req["keys"]):
        return {"status": "abstain", "answer": None}
    if req["operation"] == "sum":
        if any(type(v) not in [int, float] for v in values.values()):
            return {"status": "abstain", "answer": None}
        answer = sum(values.values())
    elif req["operation"] == "ordered":
        answer = sorted(values, key=lambda k: values[k])
    elif req["operation"] == "constraint":
        if len(values) != 2 or any(type(v) not in [int, float] for v in values.values()):
            return {"status": "abstain", "answer": None}
        answer = values[req["keys"][0]] <= values[req["keys"][1]]
    else:
        answer = values
    return {"status": "answered", "answer": answer}
