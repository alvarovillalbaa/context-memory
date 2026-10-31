"""LoCoMo text diagnostic: no hosted reader, image access, or gold in retrieval."""

from copy import deepcopy
from datetime import datetime
from pathlib import Path
import re
import statistics
from time import perf_counter

from context_memory import Memory
from context_memory.events import digest, tokens
from context_memory.examples import make_event as E, make_request as Q
from .study import ROOT, load, write


def normalize(value):
    return " ".join(re.findall(r"\w+", str(value).casefold()))


def sentence_reader(items, query):
    sentences = [s.strip() for r in items for s in re.split(r"(?<=[.!?])\s+", r["text"]) if s.strip()]
    if not sentences:
        return ""
    query_terms = tokens(query)
    return max(enumerate(sentences), key=lambda pair: (len(tokens(pair[1]) & query_terms), -pair[0]))[1]


def evaluate(stage):
    data = load(ROOT / "benchmarks/public/locomo-text-subset.json")
    data = data[:1] if stage == "pilot" else data[1:]
    rows, resources = [], []
    for conversation in data:
        group = conversation["sample_id"]
        records, views = [], []
        began = perf_counter()
        for session, turns in conversation["conversation"].items():
            if not re.fullmatch(r"session_\d+", session):
                continue
            timestamp = datetime.strptime(conversation["conversation"][session + "_date_time"], "%I:%M %p on %d %B, %Y").isoformat() + "Z"
            batch = [E(turn["dia_id"], source="LoCoMo", observed=timestamp, text=turn["speaker"] + ": " + turn["text"],
                       facts={"passage": turn["text"]}) for turn in turns]
            records.extend(batch)
            if batch:
                view = deepcopy(batch[-1]); view.update(id="summary-" + session, source="derived-summary", kind="summary",
                    parents=[r["id"] for r in batch], facts={}, text=" ".join(r["text"] for r in batch)[:300])
                view["content_sha256"] = digest({"text": view["text"], "facts": {}})
                views.append(view)
        memory = Memory(); memory.ingest(records + views)
        resources.append({"group": group, "ingest_ms": (perf_counter() - began) * 1000, **memory.footprint()})
        questions = [qa for qa in conversation["qa"] if qa.get("evidence") and qa.get("category") in [1, 2, 3, 4]][:12]
        for index, qa in enumerate(questions):
            for arm in ["recent", "full", "summary", "lexical", "structured", "oracle"]:
                req = Q(query=qa["question"], keys=["passage"], strategy="structured" if arm == "oracle" else arm,
                        as_of="2026-02-01T00:00:00Z", known_at="2026-02-01T00:00:00Z", max_tokens=600, max_bytes=2400)
                began = perf_counter()
                if arm == "oracle":
                    items = [r for r in records if r["id"] in qa["evidence"]]
                    truncated = 0
                else:
                    bundle = memory.query(req); items = bundle["items"]
                    truncated = bundle["excluded"].get("context_budget", 0)
                # No annotation, answer or evidence IDs are passed to the reader here.
                answer = sentence_reader(items, qa["question"])
                selected = {r["id"] for r in items} | {p for r in items for p in r["parents"]}
                expected = qa["answer"]
                acceptable = expected if isinstance(expected, list) else [expected]
                rows.append({"id": group + f"/qa-{index:03d}", "group": group, "arm": arm,
                             "category": qa["category"], "answer": answer, "attempted": True,
                             "strict_match": any(normalize(answer) == normalize(gold) for gold in acceptable),
                             "evidence_recall": len(selected & set(qa["evidence"])) / len(set(qa["evidence"])),
                             "selected_ids": [r["id"] for r in items], "latency_ms": (perf_counter() - began) * 1000,
                             "truncated_records": truncated})
    summaries = []
    for arm in ["recent", "full", "summary", "lexical", "structured", "oracle"]:
        selected = [r for r in rows if r["arm"] == arm]
        summaries.append({"arm": arm, "scheduled": len(selected), "attempted": len(selected),
                          "independent_conversations": len(data),
                          "strict_match": statistics.mean(r["strict_match"] for r in selected),
                          "evidence_recall": statistics.mean(r["evidence_recall"] for r in selected)})
    return {"rows": rows, "analysis": summaries, "resources": resources,
            "claims": "retrieval and exact-match diagnostics only; not official LoCoMo evaluation or human-scored answer correctness",
            "public_contamination_unknown": True, "human_audit": "deferred", "stage": stage}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(); parser.add_argument("stage", choices=["pilot", "main"])
    stage = parser.parse_args().stage
    destination = ROOT / "results" / ("public-" + stage) / "diagnostic.json"
    if destination.exists():
        raise ValueError("public outcome already exists")
    write(destination, evaluate(stage))
    print(destination.relative_to(ROOT))
