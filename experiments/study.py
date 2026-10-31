"""Bounded AI-05 study. The reader never receives gold answers or evidence IDs."""

import argparse
from collections import defaultdict
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
from random import Random
import statistics
import subprocess
from time import perf_counter

from context_memory import Memory
from context_memory.events import digest, encoded, tokens
from context_memory.memory import authorized, read
from context_memory.views import summary
from experiments.fixtures import stories, manifest

ROOT = Path(__file__).resolve().parents[1]
ARMS = ["recent", "full", "summary", "lexical", "structured", "no-temporal", "no-priority", "no-reranking",
        "no-structured", "no-summary-refresh", "no-authorization", "oracle"]


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encoded(value) + b"\n")


def load(path):
    return json.loads(path.read_text())


def percentile(values, fraction):
    values = sorted(values)
    return values[min(len(values) - 1, int((len(values) - 1) * fraction))] if values else None


def paired(rows, candidate="structured", baseline="summary", bootstrap=1000, regime=None, track=None):
    rows = [r for r in rows if (regime is None or r["regime"] == regime) and (track is None or r["track"] == track)]
    by_key = {(r["id"], r["track"], r["arm"]): r for r in rows}
    groups = defaultdict(list)
    for row in rows:
        if row["arm"] != candidate or row["kind"] not in ["current", "historical", "event-history"]:
            continue
        base = by_key[(row["id"], row["track"], baseline)]
        groups[row["group"]].append(int(row["correct"]) - int(base["correct"]))
    differences = [statistics.mean(v) for v in groups.values()]
    rng = Random(211)
    resamples = [statistics.mean(rng.choices(differences, k=len(differences))) for _ in range(bootstrap)]
    return {"candidate": candidate, "baseline": baseline, "story_count": len(differences),
            "paired_difference": statistics.mean(differences),
            "story_level_sd": statistics.stdev(differences) if len(differences) > 1 else 0,
            "ci95": [percentile(resamples, .025), percentile(resamples, .975)],
            "method": "paired story-cluster percentile bootstrap; both budget tracks stay in cluster"}


def synth(stage, count, protocol):
    groups = stories(stage, count)
    rows, resources, packets = [], [], []
    policy_fingerprint = manifest(groups)["data_policy_fingerprint"]
    for group in groups:
        memory = Memory(source_priority=protocol["source_priority"])
        began = perf_counter(); memory.ingest(group["records"])
        ingest_ms = (perf_counter() - began) * 1000
        base_footprint = memory.footprint()["stored_bytes"]
        input_bytes = len(encoded(group["records"]))
        summary_bytes = sum(len(encoded(r)) for r in group["records"] if r["kind"] == "summary")
        began = perf_counter()
        by_id = {r["id"]: r for r in group["records"]}
        for r in group["records"]:
            if r["kind"] == "summary":
                assert summary([by_id[p] for p in r["parents"]], r["id"]) == r
        summary_refresh_ms = (perf_counter() - began) * 1000
        for track in ["query", "lifecycle"]:
            for arm in ARMS:
                for case in group["cases"]:
                    req = deepcopy(case["request"])
                    strategy = arm if arm in ["recent", "full", "summary", "lexical", "structured"] else "structured"
                    if arm in ["no-structured", "no-reranking"]:
                        strategy = "lexical"
                    if arm == "no-summary-refresh":
                        strategy = "summary"
                    req["strategy"] = strategy
                    req["max_tokens"] = protocol["query_tokens"]
                    req["max_bytes"] = protocol["query_tokens"] * 4
                    # Lifecycle budget is byte-work: retained state + ingestion + derived generation
                    # + serialized context, amortized over a fixed queries-per-history schedule.
                    # It is not an equality of CPU FLOPs, dollars or tokenizer tokens.
                    preprocessing = input_bytes + base_footprint + (summary_bytes if strategy == "summary" else 0)
                    allocation = protocol["lifecycle_bytes_per_query"] - math.ceil(preprocessing / len(group["cases"]))
                    if track == "lifecycle":
                        req["max_bytes"] = max(0, min(req["max_bytes"], allocation))
                    began = perf_counter()
                    if arm == "oracle":
                        # Diagnostic intervention supplies gold evidence IDs; reader is unchanged.
                        wanted = set(case["support"])
                        items = [r for r in group["records"] if r["id"] in wanted]
                        conflicts = ["disputed"] if case["kind"] == "conflict" else []
                        bundle = {"items": items, "conflicts": conflicts, "snapshot_id": "oracle-" + digest(group),
                                  "context_bytes": len(encoded(items)) if items else 0,
                                  "token_estimate": (len(encoded(items)) + 3) // 4 if items else 0,
                                  "excluded": {}, "actual_reader_tokens": None}
                    elif arm.startswith("no-"):
                        ablation = {"no-temporal": "temporal", "no-priority": "priority",
                                    "no-reranking": "reranking", "no-authorization": "authorization"}.get(arm)
                        with memory.storage.transaction() as state:
                            if arm == "no-summary-refresh":
                                state["records"].pop(group["group"] + "/fresh-view")
                            bundle = memory._build(state, req, ablation=ablation)
                            # Avoid permanently changing the source store in this intervention.
                            if arm == "no-summary-refresh":
                                state["records"][group["group"] + "/fresh-view"] = group["records"][-1]
                    else:
                        bundle = memory.query(req)
                    outcome = read(bundle, req)
                    elapsed_ms = (perf_counter() - began) * 1000
                    ids = {r["id"] for r in bundle["items"]}
                    # A summary's evidence is its input lineage; still score its reading separately.
                    covered = ids | {p for r in bundle["items"] for p in r["parents"]}
                    required = set(case["support"])
                    recall = len(required & covered) / len(required) if required else None
                    relevant = sum(bool(({r["id"]} | set(r["parents"])) & required) for r in bundle["items"])
                    precision = relevant / len(ids) if ids else None
                    leaks = sum(not authorized(r, req) for r in bundle["items"])
                    row = {"id": case["id"], "group": case["group"], "regime": case["regime"], "kind": case["kind"],
                           "arm": arm, "track": track, "attempted": True, "valid": True,
                           "correct": outcome == case["gold"], "answer": outcome, "recall": recall,
                           "precision": precision, "selected_ids": sorted(ids), "leaks": leaks,
                           "stale": any(r["id"].endswith("/old") for r in bundle["items"]) and case["kind"] == "current",
                           "context_bytes": bundle["context_bytes"], "token_estimate": bundle["token_estimate"],
                           "actual_reader_tokens": None, "latency_ms": elapsed_ms,
                           "deadline_overshoot": elapsed_ms > req["max_latency_ms"],
                           "truncation": bundle["excluded"].get("context_budget", 0),
                           "snapshot_id": bundle["snapshot_id"], "request_sha256": digest(req),
                           "data_policy_fingerprint": policy_fingerprint}
                    rows.append(row)
                    if len(packets) < 12 and arm in ["structured", "summary"]:
                        packets.append({"case_id": case["id"], "arm": arm, "request": req, "bundle": bundle,
                                        "reader": outcome, "gold": case["gold"]})
        resources.append({"group": group["group"], "input_bytes": input_bytes,
                          "stored_bytes": base_footprint, "summary_bytes": summary_bytes,
                          "ingest_ms": ingest_ms, "summary_generation": "deterministic scalar compression",
                          "summary_refresh_ms": summary_refresh_ms,
                          "embedding_calls": 0, "model_calls": 0, "spend": {"amount": 0, "currency": "EUR"}})
    return groups, rows, resources, packets


def analyze(rows, resources):
    summary_rows = []
    for track in ["query", "lifecycle"]:
        for regime in ["normal", "shifted", "all"]:
            for arm in ARMS:
                selected = [r for r in rows if r["arm"] == arm and r["track"] == track and
                            (regime == "all" or r["regime"] == regime)]
                if not selected:
                    continue
                means = lambda name: statistics.mean(r[name] for r in selected if r[name] is not None) if any(r[name] is not None for r in selected) else None
                summary_rows.append({"track": track, "regime": regime, "arm": arm, "scheduled": len(selected),
                                     "attempted": len(selected), "failed": 0, "independent_stories": len({r["group"] for r in selected}),
                                     "accuracy": means("correct"), "evidence_recall": means("recall"),
                                     "evidence_precision": means("precision"), "stale_rate": means("stale"),
                                     "leak_count": sum(r["leaks"] for r in selected),
                                     "p50_latency_ms": percentile([r["latency_ms"] for r in selected], .5),
                                     "p95_latency_ms": percentile([r["latency_ms"] for r in selected], .95),
                                     "truncated_queries": sum(r["truncation"] > 0 for r in selected),
                                     "mean_context_bytes": means("context_bytes")})
                abstentions = [r for r in selected if r["answer"]["status"] == "abstain"]
                constraints = [r for r in selected if r["kind"] == "constraint"]
                summary_rows[-1]["abstention_precision"] = statistics.mean(r["correct"] for r in abstentions) if abstentions else None
                summary_rows[-1]["constraint_accuracy"] = statistics.mean(r["correct"] for r in constraints)
    production = [r for r in rows if r["arm"] in ["recent", "full", "summary", "lexical", "structured"]]
    return {"summaries": summary_rows, "temporal_paired": paired(rows),
            "temporal_vs_full": paired(rows, baseline="full"),
            "temporal_by_regime_track": [{"regime": regime, "track": track,
                **paired(rows, regime=regime, track=track)} for regime in sorted({r["regime"] for r in rows})
                for track in ["query", "lifecycle"]],
            "lifecycle_gate_leaks": sum(r["leaks"] for r in production),
            "deadline_overshoots": sum(r["deadline_overshoot"] for r in rows),
            "resources": {"stored_bytes": sum(r["stored_bytes"] for r in resources),
                          "ingested_bytes": sum(r["input_bytes"] for r in resources),
                          "ingestion_ms": sum(r["ingest_ms"] for r in resources),
                          "summary_refresh_ms": sum(r["summary_refresh_ms"] for r in resources),
                          "provider_calls": 0, "spend_eur": 0},
            "error_taxonomy": dict(__import__("collections").Counter(
                r["answer"]["status"] if not r["correct"] else "correct" for r in production))}


def run(stage):
    protocol = load(ROOT / "protocols/study.json")
    if stage == "main":
        freeze = load(ROOT / "protocols/freeze.json")
        for path, sha in freeze["files"].items():
            if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != sha:
                raise ValueError("frozen input changed: " + path)
        subprocess.run(["git", "cat-file", "-e", freeze["code_revision"] + "^{commit}"], cwd=ROOT, check=True)
    started_at = datetime.now(timezone.utc).isoformat()
    groups, rows, resources, packets = synth(stage, protocol[stage + "_stories"], protocol)
    directory = ROOT / "results" / stage
    if directory.exists():
        raise ValueError("outcome directory exists; use replay instead of overwriting")
    for name, value in [("dataset.json", groups), ("sample-manifest.json", manifest(groups)), ("rows.json", rows),
                        ("resources.json", resources), ("analysis.json", analyze(rows, resources)), ("audit-packets.json", packets)]:
        write(directory / name, value)
    write(directory / "execution.json", {"stage": stage, "code_revision": subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), "started_at": started_at,
        "completed_at": datetime.now(timezone.utc).isoformat(), "scheduled": len(rows), "attempted": len(rows),
        "unattempted": 0, "provider_calls": 0, "purchased_spend": 0,
        "protocol_sha256": hashlib.sha256((ROOT / "protocols/study.json").read_bytes()).hexdigest()})
    print(json.dumps({"stage": stage, "rows": len(rows), "stories": len(groups)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(); parser.add_argument("stage", choices=["pilot", "main"])
    run(parser.parse_args().stage)
