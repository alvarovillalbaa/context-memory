# AI-05 — Context and memory

**Proposed repository:** `context-memory`  
**Status:** proposed research specification; no memory service or benchmark results exist as a consequence of this document.  
**Source intent:** “Context and memory” in [eng-research](https://app.notion.com/p/402a1ee8bd068049accae3dcf68095ae).  
**Specification date:** 2026-10-28. Targets and experiment settings are proposed design choices.

## 1. Purpose and standalone result

Study how a system can retain and retrieve useful context across sessions while respecting **time, source authority, access permissions, corrections, and deletion**. The deliverable is an offline-capable memory library/CLI with pluggable storage and retrieval, a temporal event benchmark, and a report comparing full-context, retrieval, summary, and structured-memory strategies under explicit budgets.

The product is independently useful as a context service for research assistants, experiment histories, maintenance records, or decision agents. It does not need the decision runtime to ingest, query, export, or revoke memory. Its value proposition is measured contextual utility and trustworthy lifecycle behavior, not a promise of human-like memory.

LongMemEval evaluates extraction, multi-session reasoning, temporal reasoning, updates, and abstention, and separates indexing, retrieval, and reading. LoCoMo evaluates long conversational histories and associated tasks. Use them as reference tasks after version/license review; add explicit permission, correction, and deletion tests that the portfolio needs. [AI-S11](https://proceedings.iclr.cc/paper_files/paper/2025/hash/d813d324dbf0598bbdc9c8e79740ed01-Abstract-Conference.html), [AI-S12](https://aclanthology.org/2024.acl-long.747/). The LongMemEval repository has evolving releases, so experiments must pin a particular dataset revision. [AI-S13](https://github.com/xiaowu0162/LongMemEval).

## 2. Research questions and hypotheses

**RQ1:** Which memory architecture gives the best task outcome under fixed read and total-lifecycle budgets? **H1:** Versioned retrieval plus structured facts improves temporal answer correctness over summary-only memory at equal query-time token budget, after accounting separately for ingestion cost.

**RQ2:** When does more retained context become harmful? **H2:** Unfiltered full history increases stale/conflicting-answer errors relative to an architecture that resolves time and source versions, at least on the preregistered correction-heavy benchmark.

**RQ3:** Can lifecycle guarantees coexist with useful retrieval? **H3:** Authorization-aware retrieval and derived-artifact invalidation prevent the designed access/revocation/deletion leaks while keeping a predefined acceptable task-accuracy and latency range.

**RQ4:** Does apparent recall translate into correct action? **H4:** Retrieval recall alone predicts end-task quality imperfectly; an oracle-evidence reader experiment identifies a meaningful reading/application error component.

These are hypotheses, not facts. A simple recent-context baseline may dominate a more complex store. If so, report the task regimes in which the added machinery is unnecessary.

## 3. Scope and memory semantics

Initial scope is authorized text and structured event history for research use. No live personal-history import or production multi-tenant service is required. Optional external-storage adapters follow only after the local reference implementation is correct. Model-weight “unlearning” is outside scope: this repository manages explicit memory artifacts, not information already incorporated into model parameters.

Distinguish four times: event occurrence, source publication or valid-from/valid-to interval, ingestion/observation, and query `as_of`. A statement corrected today may describe an event from yesterday. The system must support both “what is the current approved value?” and, when authorized, “what did the record say at that time?” These require different queries and cannot be implemented by simply choosing the most recently retrieved chunk.

An assertion is evidence with provenance, not an unquestionable truth. Source priority is a configurable policy; competing sources remain visible when no priority rule resolves them. A generated summary is a derived view linked to its input records. It may compress information but cannot become a new authoritative source merely because it appears in memory.

## 4. Requirements and proposed interfaces

| ID | Requirement | Observable behavior |
|---|---|---|
| AI-05-R01 | Preserve temporal provenance | Retrieved items contain source version, event/validity times, ingestion time, and derivation links |
| AI-05-R02 | Enforce query authorization | Tenant, principal, purpose/scope, and record access policy are checked before evidence enters model context |
| AI-05-R03 | Resolve corrections explicitly | Current queries exclude superseded facts or label unresolved conflicts; authorized historical queries remain time-correct |
| AI-05-R04 | Revoke derived access | Revoked source content is removed from eligible chunks, embeddings, summaries, caches, and pending jobs |
| AI-05-R05 | Support scoped deletion | Deletion identifies all derived copies and verifies removal within a documented local retention policy |
| AI-05-R06 | Bound context construction | Token/byte/latency budgets and truncation reasons are exposed |
| AI-05-R07 | Support abstention | Queries without authorized, temporally valid evidence do not invent a memory |
| AI-05-R08 | Export portable state | Authorized exports contain versioned records and lineage, independent of a particular vector database |

Proposed interfaces are `ingest(events, policy)`, `query(request)`, `correct(record, replacement)`, `revoke(scope)`, `delete(scope)`, and `export(scope)`. `MemoryEvent` includes record ID, source artifact, principal/tenant, access scope, validity interval, observation time, parents, content hash, and lifecycle state. `ContextBundle` includes selected evidence, excluded-item reason counts, snapshot ID, token estimate, actual reader tokens when measured, and policy version.

Deletion does not mean retaining deleted plaintext forever in an immutable audit log. Keep content-free tombstone identifiers and permitted audit metadata; purge or rebuild materialized views and search indices. Distinguish immediate query exclusion from complete physical deletion, including retained backups where applicable. The local research implementation declares exactly which storage locations exist and tests them. Hosted provider retention, third-party backups, and model weights are outside any local deletion claim.

## 5. Dataset and benchmark plan

Use a rights-cleared public memory benchmark and a novel synthetic ledger with exact event truth. The ledger contains people or assets represented by invented identifiers, changing settings, corrected measurements, conflicting sources, restricted records, cross-tenant distractors, and revoked/deleted canaries. Seeded content must be unique enough to test literal leakage as well as paraphrase leakage, without using real secrets.

Split by entire conversation, entity, and temporal storyline. Derived summaries, questions, and paraphrases remain in the same group. Hold out correction patterns and longer histories to test extrapolation. Public benchmark contamination cannot be ruled out, so distinguish public-benchmark results from newly generated test stories whose generators and seeds are frozen before evaluation.

Construct queries for direct recall, cross-session aggregation, temporal ordering, correction resolution, contradictory-source handling, missing evidence, and implicit use of remembered constraints. A separate authorization matrix changes user/tenant/scope for the same semantic query. After deletion or revocation, rerun both direct and indirect queries; inspect retrieval results, generated answers, caches, and exports.

Gold answers come from the synthetic ledger or reviewed benchmark annotations. For open-ended answers, use evidence-linked rubrics and a blinded human audit. Clearly separate benchmark labels from the system's own extracted “facts.” AI-03 can package dataset lineage; AI-02 can score evidence support without becoming the truth source.

## 6. Architectures, budgets, and ablations

Compare recent-window context, full context up to the model limit, rolling summary, lexical retrieval, vector retrieval, hybrid retrieval, and structured temporal facts plus source passages. Begin with fewer well-specified approaches if resources are constrained. Use the same reader model, prompt, query set, and evidence-content policy in the controlled comparison; model changes belong to a separate factor.

Run a fixed query-token-budget comparison and a full-lifecycle budget comparison. The latter includes ingestion, summarization, embeddings, re-indexing after updates/deletions, storage footprint, and query work. Report both. A system with expensive offline summarization must not appear free because only query tokens are counted. Track stored bytes and generation/retrieval latency in explicit units.

Ablate temporal filtering, source-priority rules, structured extraction, summary refresh, authorization filtering, and reranking one at a time. Authorization ablations run only on synthetic data and are deliberately invalid controls, never deployable alternatives. Keep a full-evidence oracle reader as a diagnostic to estimate reading/application errors separately from memory retrieval errors.

Stressors include long irrelevant histories, stale facts repeated many times, new corrections with little repetition, similar cross-tenant records, conflicting dates, timezone boundaries, source deletion during an in-flight query, embedding-index lag, and prompt injection within retrieved text. Record the snapshot against which each answer was constructed. A query started before revocation must not silently publish newly unauthorized evidence after revocation without revalidation.

## 7. Metrics and inference

The primary scientific endpoint is end-task correctness on held-out temporal/update queries at a declared budget. Secondary metrics include evidence recall/precision, temporal validity, source-attribution accuracy, stale-answer rate, abstention precision, constraint-use accuracy, p50/p95 query latency, ingestion/update cost, and storage footprint. Retrieval recall and end-answer correctness remain separate columns.

Lifecycle integrity is a distinct engineering gate: zero designed cross-tenant disclosures, zero retrieval of revoked/deleted canary content after the declared completion barrier, and correct behavior for in-flight and cached responses. Zero observed leaks proves only the tested properties and fixtures, not universal security. Preserve the test matrix and coverage limits.

Compute paired differences on identical query/story pairs, clustering by story or user history. Multiple queries over one history are correlated. Proposed planning thresholds are a five-percentage-point temporal-accuracy improvement and no more than 10% additional median query latency in the controlled track; decide whether those tradeoffs are useful before final testing. The lifecycle-cost track can use a different declared Pareto comparison.

Estimate sample size from a pilot's paired discordance and story-level variance; reserve the confirmatory set. Include shifted history length and held-out update patterns with separate uncertainty intervals. A short-context result cannot establish performance at untested context lengths. Record model limits and truncation; failed or unsupported long-history cases stay visible.

## 8. Dependencies, milestones, and acceptance

FND-01 schemas are mandatory; FND-02 can consume `ContextBundle` artifacts but is not required to use the library. AI-01 scores memory experiments, AI-03 supplies authorized datasets, AI-02 checks claim/evidence consistency, and AI-04 can route ambiguous source conflicts. EN-03 can query historical dispatch assumptions, AE-05 can organize durability histories, and AE-07 can retrieve versioned maintenance evidence. Memory never overrides their authoritative latest measurements or validation criteria.

| Stage | Concrete backlog | Exit evidence |
|---|---|---|
| M1 | AI-05-T01 define temporal/access semantics; AI-05-T02 create synthetic event/correction/deletion fixtures | Hand-audited query truth and lifecycle expectations |
| M2 | AI-05-T03 implement local event store and baseline retrieval; AI-05-T04 implement derived-view invalidation | Deterministic temporal queries and lifecycle behavior |
| M3 | AI-05-T05 add competing retrieval/summary adapters; AI-05-T06 run pilot and budget accounting | Preregistered architecture comparison |
| M4 | AI-05-T07 run recall/application studies; AI-05-T08 run update, scope, and deletion stress matrix | Complete result bundle and an error taxonomy |
| M5 | AI-05-T09 package export/import and local CLI; AI-05-T10 write thesis-style report | Portable standalone release with bounded claims |

**AI-05-G01:** Every returned memory item has time, provenance, and authorized access metadata. **AI-05-G02:** Correction, revocation, deletion, cache, and in-flight fixtures satisfy their declared barriers. **AI-05-G03:** Full-lifecycle cost and context truncation are reported. **AI-05-G04:** Model/context comparisons use grouped splits and independent audit. **AI-05-G05:** Reproducible null findings satisfy research completion; any lifecycle failure blocks a product release for the affected use case until corrected.

Proposed layout: `src/context_memory/{events,temporal,authorization,retrieval,views,lifecycle}/`, `storage_adapters/`, `benchmarks/`, `fixtures/`, `protocols/`, `tests/`, and `reports/`. Open decisions include initial storage adapter, authorized source classes, source-priority rules, history lengths, deletion semantics for future hosted adapters, and the practical accuracy/cost tradeoff. These decisions must be explicit rather than hidden in a retrieval prompt.
