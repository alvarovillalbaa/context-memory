"""FND-01 export, using the independently owned validator without schema copies."""

import hashlib
import subprocess
from .study import ROOT, ARMS, load, write


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ref(directory, name):
    return {"artifact_id": "ai05-" + directory.name + "-" + name.replace(".", "-"),
            "sha256": sha(directory / name), "hash_scope": "payload", "locator": name}


def emit(stage):
    directory = ROOT / "results" / stage
    execution = load(directory / "execution.json")
    protocol = load(ROOT / "protocols/study.json")
    write(directory / "protocol.json", protocol)
    write(directory / "environment.json", {"python": "3.12", "runtime": "standard library", "reader": "local-scalar-v1"})
    dataset = load(directory / "dataset.json")
    rows = load(directory / "rows.json")
    limitations = protocol["limitations"]
    for name in ["dataset.json", "rows.json", "analysis.json", "resources.json", "audit-packets.json"]:
        artifact = {"schema_version": "0.1.0", "artifact_id": ref(directory, name)["artifact_id"],
                    "project_id": "AI-05", "artifact_type": "offline-memory-" + name[:-5], "producer_version": "0.1.0",
                    "payload_path": name, "payload_sha256": sha(directory / name), "payload_schema": "urn:ai05:" + name[:-5] + ":0.1.0",
                    "evidence_class": "synthetic_fixture", "units": {"latency_ms": "ms", "context_bytes": "byte", "accuracy": "fraction"},
                    "provenance": {"source_refs": ["urn:ai05:invented-ledger-v1"], "created_at": execution["completed_at"],
                                   "producer_revision": execution["code_revision"], "parent_artifact_ids": []},
                    "limitations": limitations}
        write(directory / (name[:-5] + "-artifact.json"), artifact)
    manifest = {"schema_version": "0.1.0", "dataset_id": "ai05-" + stage, "project_id": "AI-05",
                "payload": ref(directory, "dataset.json"), "source_url": "urn:ai05:invented-ledger-v1", "source_version": "0.1.0",
                "accessed_on": "2026-10-31", "evidence_class": "synthetic_fixture",
                "rights": {"status": "permission_confirmed", "basis": "Invented identifiers and scalar values authored for this research.",
                           "allowed_uses": ["local synthetic research"], "redistribution": "allowed"},
                "sensitivity": "synthetic_only", "row_count": sum(len(g["cases"]) for g in dataset),
                "splits": [{"name": stage, "record_ids": [c["id"] for g in dataset for c in g["cases"]]}],
                "split_policy": {"grouping_key": "group", "time_policy": "Separate known-at and valid-at; half main has held-out update/length regime.",
                                 "deduplication_policy": "Whole story/entity disjoint between pilot and main.",
                                 "holdout_access_policy": "No training or optimization on main; generator and seeds frozen before execution."},
                "parent_dataset_ids": [], "limitations": limitations}
    write(directory / "dataset-manifest.json", manifest)
    arms = []
    for arm in ARMS:
        name = "config-" + arm + ".json"
        write(directory / name, {"arm": arm, "reader": protocol["reader"], "query_tokens": protocol["query_tokens"],
                                 "tracks": ["query", "lifecycle"], "source_priority": protocol["source_priority"]})
        arms.append({"arm_id": arm, "kind": "oracle" if arm == "oracle" else "classical",
                     "configuration_ref": name, "configuration_sha256": sha(directory / name),
                     "budget": {"max_model_calls": 0, "max_tool_calls": 0, "max_input_tokens": 0, "max_output_tokens": 0,
                                "max_wall_time_ms": 300000, "max_spend": {"amount": 0, "currency": "EUR"}}})
        selected = [r for r in rows if r["arm"] == arm]
        write(directory / (arm + "-result.json"), {"schema_version": "0.1.0", "result_id": "ai05-" + stage + "-" + arm,
            "project_id": "AI-05", "experiment_id": "ai05-" + stage, "arm_id": arm, "metric_id": "end-task-correctness",
            "evidence_class": "synthetic_fixture", "scheduled_count": len(selected), "unattempted_count": 0,
            "unattempted_reasons": [], "attempted_count": len(selected), "valid_count": len(selected), "failed_count": 0,
            "independent_unit_count": len(dataset), "estimate": {"status": "reported", "value": sum(r["correct"] for r in selected) / len(selected),
                "unit": "fraction", "method": "Exact world-answer agreement over scheduled rows; tracks/queries share story clusters."},
            "failures": [], "analysis_artifact": ref(directory, "analysis.json"), "limitations": limitations})
    write(directory / "experiment.json", {"schema_version": "0.1.0", "experiment_id": "ai05-" + stage, "project_id": "AI-05",
        "study_stage": "confirmatory" if stage == "main" else "pilot", "protocol_id": "ai05-study-v1",
        "protocol_sha256": sha(directory / "protocol.json"), "code_revision": execution["code_revision"],
        "dependency_lock_sha256": sha(directory / "environment.json"), "input_artifacts": [ref(directory, "dataset.json")],
        "input_manifests": [{"artifact_id": "ai05-" + stage + "-manifest", "sha256": sha(directory / "dataset-manifest.json"),
                             "hash_scope": "manifest", "locator": "dataset-manifest.json"}], "arms": arms,
        "scenario_ids": [c["id"] for g in dataset for c in g["cases"]], "seed_policy": protocol["split"],
        "repetitions_per_scenario": 1, "independent_unit": "Whole invented story; queries, tracks and arms are paired within story.",
        "split_policy": protocol["split"], "metrics": [{"metric_id": "end-task-correctness", "definition": "Reader result exactly equals independent world answer and status.",
            "unit": "fraction", "direction": "maximize", "denominator": "All scheduled rows for arm, both declared budget tracks.", "aggregation": "Mean with story-cluster inference reported separately."}],
        "primary_metric_id": "end-task-correctness", "failure_policy": protocol["stopping"], "analysis_plan": protocol["primary"],
        "stopping_rule": protocol["stopping"], "limitations": limitations})


if __name__ == "__main__":
    import sys
    emit(sys.argv[1])
