"""Derive secondary diagnostics without changing any frozen original outcomes."""

from collections import defaultdict
from datetime import datetime
from experiments.study import ROOT, load, write


def dt(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


dataset = load(ROOT / "results/main/dataset.json")
cases = {c["id"]: c for g in dataset for c in g["cases"]}
records = {r["id"]: r for g in dataset for r in g["records"]}
world = {g["group"]: g["world"] for g in dataset}
aggregated = defaultdict(lambda: {"rows": 0, "selected_items": 0, "temporally_valid_items": 0,
    "current_queries": 0, "stale_answers": 0, "correct_answers_with_complete_recall": 0,
    "complete_recall_queries": 0})
for row in load(ROOT / "results/main/rows.json"):
    result = aggregated[(row["track"], row["arm"])]
    result["rows"] += 1
    query = cases[row["id"]]["request"]
    for rid in row["selected_ids"]:
        record = records[rid]
        result["selected_items"] += 1
        valid = (dt(record["observed_at"]) <= dt(query["known_at"]) and
                 dt(record["valid_from"]) <= dt(query["as_of"]) and
                 (record["valid_to"] is None or dt(query["as_of"]) < dt(record["valid_to"])))
        result["temporally_valid_items"] += int(valid)
    if row["kind"] == "current":
        result["current_queries"] += 1
        result["stale_answers"] += int(row["answer"] == {"status": "answered", "answer": {"setting": world[row["group"]]["old"]}})
    if row["recall"] == 1:
        result["complete_recall_queries"] += 1
        result["correct_answers_with_complete_recall"] += int(row["correct"])
packets = load(ROOT / "results/main/audit-packets.json")
attribution_count = 0
for packet in packets:
    for returned in packet["bundle"]["items"]:
        original = records[returned["id"]]
        assert returned == original
        attribution_count += 1
write(ROOT / "reports/secondary.json", {"by_arm_track": [{"track": key[0], "arm": key[1], **value}
    for key, value in aggregated.items()], "source_attribution": {"scope": "retained representative packets only",
    "packet_count": len(packets), "items_with_exact_source_version_and_content": attribution_count},
    "note": "The original rows.stale is stale-context selection, not stale-answer rate; answers are assessed separately here."})
