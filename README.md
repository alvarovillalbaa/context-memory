# context-memory

<!-- project-family:start -->
> **Project family:** [Engineering Research](https://github.com/alvarovillalbaa#engineering-research) · **Area:** AI
<!-- project-family:end -->

Last updated: 2026-11-16

AI-05: offline temporal memory, local lifecycle controls and an architecture
comparison. Python 3.11+, standard library only at runtime. FND-01 validation
uses the separately owned `research-contracts` package and its dependencies.

```sh
PYTHONPATH=src python3 -m context_memory demo
PYTHONPATH=src python3 -m context_memory --help
PYTHONPATH=src python3 -m unittest discover -s tests/unit
```

Read [semantics](docs/references/semantics.md) before using the Python API or
JSON-file store. The CLI trusts the local caller to supply identity and scope;
it is not an authentication service. Use invented data for this research release.
No hosted services, providers, external databases or model downloads are used.

The opt-in [strict temporal profile](successors/temporal-admissibility-v1.1/README.md)
refuses timestamps that the original microsecond engine would compare with lost
precision or normalize from malformed clock or offset fields. The historical
[v1.0 migration note](docs/references/temporal-admissibility-v1.md) preserves the old
API, schemas and first outcomes; consumers are not automatically migrated.

The [source specification](docs/provenance/AI-05-context-memory.md) defines the
scope. Read the [report](reports/thesis.md), [acceptance map](docs/references/acceptance.md),
[frozen protocol](protocols/study.json) and [main analysis](results/main/analysis.json).
The primary temporal contrast is null; synthetic success does not transfer to
the public conversation diagnostic. Human audit is deferred per user request.
No redistribution license is assigned to original code in this initial
personal release; third-party benchmark material keeps its own license.

Library use:

```python
from context_memory import Memory, JsonStorage
from context_memory.examples import example
from context_memory.memory import read

event, request = example()  # invented data
memory = Memory(JsonStorage("example.state.json"), source_priority={"approved": 10})
memory.ingest([event])
bundle = memory.query(request)
print(read(bundle, request))
memory.delete({"tenant": "tenant-a", "scope": "research"})
```

The CLI accepts JSON through `--input FILE` or stdin; use `--store STATE` for
`ingest`, `query`, `correct`, `revoke`, `delete`, `export`, `import` and `footprint`.
`--policy FILE` is a source-priority mapping. A correction input has
`record_id` and `replacement`; lifecycle inputs require exact tenant/scope.
Exports are caller-owned and need a separate retention policy. Commands return
JSON; invalid input exits 2. Run `demo` without a state file for a read-only demo.

Reproduction with the separately owned validator installed or on `PYTHONPATH`:

```sh
PYTHONPATH=src:.:../research-contracts/src python3.12 scripts/verify.py
git diff --check
```

If validator dependencies already exist in a read-only environment, use
`scripts/run.py --dependency-site PATH scripts/verify.py`. This task installed
nothing because Storage Guard was below reserve. `scripts/check_source_export.py`
verifies gitless exports with networking denied; that is not fresh installation.
Original study directories are immutable: verification replays in memory.

[References](REFERENCES.md) · [Sources](SOURCES.md) · [Evidence limits](GAPS.md)
