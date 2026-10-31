"""Envelope the public/lifecycle diagnostics and a standalone ContextBundle example."""

from datetime import datetime, timezone
import subprocess
from context_memory import Memory
from context_memory.examples import example
from experiments.study import ROOT, write
from experiments.envelopes import sha

revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
r, req = example(); memory = Memory(); memory.ingest([r])
write(ROOT / "examples/context-bundle.json", memory.query(req))
write(ROOT / "examples/event.json", r)
write(ROOT / "examples/request.json", req)
for directory, name, kind, evidence, source in [
    (ROOT / "examples", "context-bundle.json", "ContextBundle", "synthetic_fixture", "urn:ai05:invented-example-v1"),
    (ROOT / "results/public-main", "diagnostic.json", "public-diagnostic", "derived", "https://github.com/snap-research/locomo/tree/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376"),
    (ROOT / "results/public-pilot", "diagnostic.json", "public-diagnostic", "derived", "https://github.com/snap-research/locomo/tree/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376"),
    (ROOT / "results/lifecycle", "matrix.json", "lifecycle-matrix", "synthetic_fixture", "urn:ai05:invented-canary-v1")]:
    write(directory / (name[:-5] + "-artifact.json"), {"schema_version": "0.1.0",
        "artifact_id": "ai05-" + directory.name + "-" + kind, "project_id": "AI-05", "artifact_type": kind,
        "producer_version": "0.1.0", "payload_path": name, "payload_sha256": sha(directory / name),
        "payload_schema": "urn:ai05:" + kind + ":0.1.0", "evidence_class": evidence,
        "units": {"latency_ms": "ms", "evidence_recall": "fraction"},
        "provenance": {"source_refs": [source], "created_at": datetime.now(timezone.utc).isoformat(),
            "producer_revision": revision, "parent_artifact_ids": []},
        "limitations": ["Bounded offline research; no production claim.", "Public source material remains CC-BY-NC-4.0 where applicable."]})
