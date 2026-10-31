# AI-05 development acceptance

Last updated: 2026-10-31

The user authorized one spec, Git/PR delivery, and explicitly declined review.
Development acceptance and human-audited scientific acceptance are separate.
This file maps the original source spec; it does not replace its requirements.

| Requirement | Current evidence |
|---|---|
| R01 temporal provenance | Strict MemoryEvent contract, full returned records; provenance, retroactive/historical and timezone unit checks |
| R02 query authorization | Tenant/principal/scope/purpose tests; candidate benchmark leak counts; parent eligibility before retrieval |
| R03 corrections/conflicts | Explicit supersedes graph, current/historical and future-valid tests; unresolved ties abstain |
| R04 derived revocation | Transitive views/chunks, rebuilt index, cleared cache/jobs; eight-case lifecycle matrix |
| R05 scoped deletion | Content-free tombstones, file reload/purge and anti-resurrection tests; declared local retention boundary |
| R06 budgets | Whole-record byte/token estimates and truncation; cooperative deadline; both tracks and external latency accounting |
| R07 abstention | Missing/private/conflict/invalid-numeric cases; independent world truth checker |
| R08 portable state | Export/import API and CLI, strict schema, scope/hash/lineage validation and atomic rejection |

| Backlog | Delivery |
|---|---|
| T01–T02 semantics/fixtures | `docs/references/semantics.md`, versioned synthetic ledger, exact world constants, source/license records; human hand audit deferred |
| T03–T04 store/invalidation | `src/context_memory`, two storage adapters, derived lineage and completion barriers |
| T05–T06 adapters/pilot | Five explicit strategies, retained pilots, query/lifecycle accounting, Git freeze |
| T07–T08 studies/stress | Main 7,488 rows; public 216-row main diagnostic; oracle, ablations, shifts, error taxonomy and lifecycle matrix |
| T09 packaging | Python API, CLI, four domain schemas, standalone examples and FND-01 envelopes; gitless replay receipt |
| T10 report | `reports/thesis.md`, all outcomes including null results and limits |

| Gate | Disposition |
|---|---|
| G01 time/provenance/access metadata | Passed by strict validation, returned-record checks and domain schema checks |
| G02 corrections/revocation/deletion/cache/in-flight | Passed within declared local completion barrier; zero candidate fixture leaks |
| G03 full lifecycle/truncation | Reported in separate tracks, resource ledger and limits; no cost/SLA inference |
| G04 grouped comparisons/independent audit | Grouped data and separate programmatic world checker passed; human review explicitly deferred by user; no claim of full human research acceptance |
| G05 null finding/lifecycle release | Null primary result retained; candidate lifecycle fixtures pass; no production or hosted qualification |

Open choices resolved: local storage only; invented text plus pinned public
noncommercial benchmark; explicit source priorities; normal/long histories;
logical purge policy without hosted backups; five-point improvement/10% median
latency tolerance. Unselected optional capabilities are vector/hybrid storage,
hosted models and producer-consumer study integrations. FND-01 format
compatibility is implemented without importing other domain code.

The request's “No necesito revisión” defers human audit. It does not manufacture
human labels, public-answer correctness, production permission enforcement or
secure physical erasure. Fresh installation and hosted CI are unverified.
