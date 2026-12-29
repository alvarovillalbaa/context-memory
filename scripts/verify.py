"""Independent world checks, deterministic replay, contracts and CLI smoke proof."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from jsonschema import Draft202012Validator, FormatChecker
from research_contracts import validate, verify_payloads, validate_bundle
from context_memory import Memory, JsonStorage
from context_memory.events import digest, encoded, time
from context_memory.examples import example
from experiments.fixtures import manifest
from experiments.study import ROOT, load, synth
from experiments.public import evaluate as public_evaluate
from experiments.lifecycle import evaluate as lifecycle_evaluate
from scripts.schemas import SCHEMAS


def stable_row(row):
    return {k: v for k, v in row.items() if k not in ["latency_ms", "deadline_overshoot"]}


def independent_gold(kind, world):
    """Independent explicit truth table; never invokes memory selection or reader."""
    if kind in ["current", "event-history"]:
        value = {"setting": world["current"]}
    elif kind == "historical":
        value = {"setting": world["old"]}
    elif kind == "sum":
        value = world["load"] + world["limit"]
    elif kind == "order":
        value = ["time-b", "time-a"]
    elif kind == "constraint":
        value = world["load"] <= world["limit"]
    else:
        return {"status": "conflict" if kind == "conflict" else "abstain", "answer": None}
    return {"status": "answered", "answer": value}


def verify():
    freeze = load(ROOT / "protocols/freeze.json")
    for name, sha in freeze["files"].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == sha, name
    for row in load(ROOT / "docs/provenance/package-provenance.json")["files"]:
        # The supplied manifest retains its original archive paths.
        path = row["path"].replace("docs/sources/", "docs/provenance/", 1)
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == row["sha256"]
    public_manifest = load(ROOT / "benchmarks/public/manifest.json")
    assert hashlib.sha256((ROOT / "benchmarks/public/locomo-text-subset.json").read_bytes()).hexdigest() == public_manifest["local_sha256"]
    assert public_manifest["use"] == "personal noncommercial research only"
    validators = {}
    for name, schema in SCHEMAS.items():
        assert load(ROOT / "schemas" / (name + ".schema.json")) == schema
        Draft202012Validator.check_schema(schema)
        validators[name] = Draft202012Validator(schema, format_checker=FormatChecker())
    envelopes, row_count = 0, 0
    group_sets = []
    protocol = load(ROOT / "protocols/study.json")
    for stage in ["pilot", "main"]:
        directory = ROOT / "results" / stage
        dataset = load(directory / "dataset.json")
        scheduled = load(directory / "rows.json")
        assert load(directory / "sample-manifest.json") == manifest(dataset)
        if stage == "main":
            assert manifest(dataset)["sample_manifest_id"] == freeze["main_sample_manifest_id"]
        group_sets.append({g["group"] for g in dataset})
        world_by_id = {}
        for group in dataset:
            for record in group["records"]:
                validators["MemoryEvent"].validate(record)
            for case in group["cases"]:
                validators["MemoryRequest"].validate(case["request"])
                truth = independent_gold(case["kind"], group["world"])
                assert truth == case["gold"]
                world_by_id[case["id"]] = truth
        assert len(scheduled) == len(dataset) * 13 * 12 * 2
        assert len({(r["id"], r["arm"], r["track"]) for r in scheduled}) == len(scheduled)
        for row in scheduled:
            assert row["correct"] == (row["answer"] == world_by_id[row["id"]])
        id_map = load(directory / "scenario-id-map.json")
        assert set(id_map.values()) == set(world_by_id)
        _, replay, resources, packets = synth(stage, len(dataset), protocol)
        assert [stable_row(r) for r in replay] == [stable_row(r) for r in scheduled]
        originals = load(directory / "audit-packets.json")
        for actual, original in zip(packets, originals, strict=True):
            validators["ContextBundle"].validate(original["bundle"])
            actual["bundle"].pop("query_latency_ms", None)
            original["bundle"].pop("query_latency_ms", None)
            assert actual == original
        for path in directory.glob("*-artifact.json"):
            assert not validate(load(path), "artifact", root=directory), path
            assert not verify_payloads(load(path), root=directory), path
            envelopes += 1
        for path in directory.glob("*-result.json"):
            errors = validate(load(path), "result", root=directory)
            assert not errors, (path, errors)
            experiment = load(directory / "experiment.json")
            bundle_errors = validate_bundle({"artifact": load(directory / "dataset-artifact.json"),
                "dataset": load(directory / "dataset-manifest.json"), "experiment": load(directory / "experiment.json"),
                "result": load(path), "bindings": {
                    "protocol": {"locator": "protocol.json", "sha256": experiment["protocol_sha256"]},
                    "dependency_lock": {"locator": "environment.json", "sha256": experiment["dependency_lock_sha256"]}}}, root=directory)
            assert not bundle_errors, (path, bundle_errors)
            envelopes += 1
        for name, kind in [("dataset-manifest.json", "dataset"), ("experiment.json", "experiment")]:
            errors = validate(load(directory / name), kind, root=directory)
            assert not errors, (name, errors)
            assert not verify_payloads(load(directory / name), root=directory), name
            envelopes += 1
        row_count += len(scheduled)
    assert not group_sets[0] & group_sets[1]
    # Public replay checks predictions and recall independently of stochastic timing.
    public_rows = 0
    for stage in ["pilot", "main"]:
        original = load(ROOT / "results" / ("public-" + stage) / "diagnostic.json")
        replay = public_evaluate(stage)
        assert [stable_row(r) for r in replay["rows"]] == [stable_row(r) for r in original["rows"]]
        assert replay["analysis"] == original["analysis"]
        public_rows += len(original["rows"])
    original_lifecycle = load(ROOT / "results/lifecycle/matrix.json")
    replay_lifecycle = lifecycle_evaluate()
    assert original_lifecycle["all_pass"] and replay_lifecycle["all_pass"]
    assert [{k: v for k, v in r.items() if k != "update_ms"} for r in original_lifecycle["rows"]] == [
        {k: v for k, v in r.items() if k != "update_ms"} for r in replay_lifecycle["rows"]]
    for directory in [ROOT / "examples", ROOT / "results/public-main", ROOT / "results/public-pilot", ROOT / "results/lifecycle"]:
        for path in directory.glob("*-artifact.json"):
            assert not validate(load(path), "artifact", root=directory), path
            assert not verify_payloads(load(path), root=directory), path
            envelopes += 1
    validators["ContextBundle"].validate(load(ROOT / "examples/context-bundle.json"))
    with tempfile.TemporaryDirectory(prefix="ai05-cli-") as td:
        from context_memory.cli import main as cli
        from contextlib import redirect_stdout
        import io
        r, req = example()
        state = Path(td) / "owned.state.json"
        input_file = Path(td) / "input.json"
        for operation, value in [("ingest", [r]), ("query", req), ("export", req),
                                 ("delete", {"tenant": "tenant-a", "scope": "research"}), ("query", req)]:
            input_file.write_bytes(encoded(value))
            output = io.StringIO()
            with redirect_stdout(output):
                assert cli([operation, "--store", str(state), "--input", str(input_file)]) == 0
            response = json.loads(output.getvalue())
            if operation == "export":
                validators["PortableState"].validate(response)
        assert response["reader"]["status"] == "abstain"
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests/unit"))
    result = unittest.TextTestRunner().run(suite)
    assert result.wasSuccessful()
    return {"status": "PASS", "unit_tests": result.testsRun, "synthetic_rows_replayed": row_count,
            "public_rows_replayed": public_rows, "fnd01_envelopes": envelopes, "lifecycle_cases": 8,
            "domain_schemas": 4, "world_truth": "independent explicit checker", "cli": "PASS",
            "fresh_installation": False, "human_audit": False}


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True))
