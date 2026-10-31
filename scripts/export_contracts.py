"""Correct FND-only metadata after validation, preserving frozen study outcomes."""

from pathlib import Path
import shutil
import sys
from experiments.envelopes import emit, sha
from experiments.study import ROOT, load, write


def export(stage):
    directory = ROOT / "results" / stage
    # Keep the failed metadata before correcting identifiers/enums; no result changes.
    failures = ROOT / "results/failures/contracts-v1" / stage
    for name in ["dataset-manifest.json", "experiment.json"]:
        if (directory / name).exists() and not (failures / name).exists():
            failures.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(directory / name, failures / name)
    emit(stage)
    dataset = load(directory / "dataset-manifest.json")
    mapping = {rid.replace("/", ":"): rid for split in dataset["splits"] for rid in split["record_ids"]}
    assert len(mapping) == dataset["row_count"]
    write(directory / "scenario-id-map.json", mapping)
    for split in dataset["splits"]:
        split["record_ids"] = [rid.replace("/", ":") for rid in split["record_ids"]]
    write(directory / "dataset-manifest.json", dataset)
    experiment = load(directory / "experiment.json")
    experiment["scenario_ids"] = [rid.replace("/", ":") for rid in experiment["scenario_ids"]]
    experiment["input_manifests"][0]["sha256"] = sha(directory / "dataset-manifest.json")
    for arm in experiment["arms"]:
        arm["kind"] = "classical"
    write(directory / "experiment.json", experiment)


if __name__ == "__main__":
    export(sys.argv[1])
