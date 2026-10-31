# context-memory

Last updated: 2026-10-31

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

The [source specification](docs/sources/AI-05-context-memory.md) defines the
scope. Study protocol, results and acceptance evidence will be linked here when
executed. No redistribution license is assigned to original code in this initial
personal release; third-party benchmark material keeps its own license.
