# AI-05: bounded temporal-memory study

Last updated: 2026-10-31

## Question and decision

Under a fixed query allowance, does explicit temporal/source selection improve
temporal answer correctness over a refreshed compressed summary? The frozen
primary result is **zero paired difference**, with a story-cluster 95% bootstrap
interval of [0, 0]. The proposed five-percentage-point improvement is not met.
The study does not justify promoting structured memory as generally superior.
A valid null finding is retained.

## Scope and method

The standalone library implements ingestion, current/historical query,
correction, derived summaries, revocation, deletion, portable export/import and
CLI operations. It has in-memory and POSIX JSON-file storage adapters. Source
priority is explicit policy; summaries inherit their parents' access and cannot
grant themselves authority. See [semantics](../docs/references/semantics.md).

The selected scope is the spec's initial local research implementation. Five
candidate strategies share one store and fixed scalar reader: recent context,
oldest-first full history within the allowance, rolling scalar summary, lexical
retrieval and structured facts plus their source passages. Six single-factor
ablations and an unbudgeted evidence oracle are diagnostic controls. Vector and
hybrid retrieval remain unselected because no embedding model was selected;
the spec explicitly permits fewer initial approaches. No providers are called.

The pilot uses four invented story/entity groups. The main study uses 24 new
groups, 13 query types, 12 arms and two budget tracks: 7,488 scheduled and
attempted rows, no failed executions or omitted attempts. Half the main groups
have 40 irrelevant events and a later retroactive correction, rather than the
normal eight distractors. Direct/current/historical recall, aggregation,
ordering, constraints, conflicts, missing facts and each authorization axis
are included. Repeated queries and budget tracks are clustered by story.

`protocols/freeze.json` binds code, protocol, generator, seeds, public dataset,
schemas and the main sample manifest before outcome execution. The first pilot
had incomplete source provenance; it remains under `results/pilot-initial`.
The provenance pilot remains under `results/pilot-provenance`; final pilot
outputs include the expanded resource metrics. Neither pilot is confirmation.
The degenerate zero pilot variance cannot support a population power claim.

The query allowance is 600 estimated tokens / 2,400 UTF-8 bytes of complete
evidence including metadata. The lifecycle track additionally charges ingestion,
retained state and summary-generation bytes over a fixed 13-query schedule.
Its 5,000-byte-work allowance is an explicit accounting proxy, not equal CPU,
model tokens or spend. Source records and indices are retained for lifecycle
validation in all strategies; these are selection-policy comparisons within a
common store, not comparisons of independently optimized database systems.

## Main results

| Candidate | Query-track task accuracy | Lifecycle-track task accuracy | Query evidence recall |
|---|---:|---:|---:|
| Recent | 50.00% | 50.00% | 35.71% |
| Full within allowance | 76.92% | 61.54% | 57.14% |
| Refreshed summary | 76.92% | 61.54% | 85.71% |
| Lexical | 76.92% | 61.54% | 100.00% |
| Structured | 100.00% | 73.08% | 100.00% |

These are all-query descriptive rates. They must not replace the primary
temporal/update contrast: structured and refreshed summary tie on temporal
cases in both tracks and both normal/shifted regimes. `analysis.json` retains
separate regime intervals. The synthetic generator makes outcomes highly
regular; [0, 0] reflects those fixtures, not universal certainty.

The local query median was 0.776 ms for structured versus 0.732 ms for summary
(about 6.1% additional time), within the proposed 10% tolerance on this run.
This observational single-process timing does not establish a production SLA.
Retained source state totaled 613,032 bytes across the 24 histories; ingesting
499,464 input bytes took 23.03 ms, with 1.27 ms measured scalar-summary refresh
work. Update/deletion timing is retained in the separate lifecycle matrix.
The run made zero provider/embedding calls and purchased no compute.

There were no unauthorized returned items in candidate API arms. Removing
authorization on invented data produced 288 unauthorized selected items in the
query track. This invalid control demonstrates fixture sensitivity and is
never a candidate configuration. Other ablations expose missing source
priority, temporal selection, structured extraction, summary refresh or ranking.
An evidence oracle is diagnostic and exceeds candidate information constraints.

Lexical retrieval's perfect synthetic evidence recall coexists with 76.92%
task accuracy: recall does not resolve source conflicts or guarantee correct
application. Full-lifecycle accounting substantially reduces performance on
long histories. `reports/secondary.json` separates temporal validity, stale
answers and representative source-attribution checks. The original `stale`
column means stale context selection; it is not renamed into an answer metric.

## Public diagnostic and reader limit

The pinned, attributed CC-BY-NC-4.0 LoCoMo text subset contains four whole
conversations: one pilot and three main. The first 12 evidence-bearing questions
per conversation are selected before evaluation. Main diagnostics contain 216
rows (36 questions × six arms). Public contamination is unknown.

Lexical/structured evidence recall is 20.07%, versus 2.18% for full context within
the allowance and zero for recent/summary. The oracle has 100% evidence recall.
All arms, including the oracle, have zero strict normalized answer matches with
the fixed lexical sentence reader. This is a concrete reading/application
failure and prevents an LLM-quality claim. The scalar structured adapter does
not extract arbitrary facts from conversations; on public text it behaves as
lexical passage retrieval. These diagnostics are not official LoCoMo benchmark
scores and no open-ended semantic correctness or human scores are claimed.

## Lifecycle integrity and reproduction

Eight designed stress cases cover in-memory/file storage, revocation/deletion,
direct/indirect queries, nested views, cache/export checks, stale index/cache IDs
and pending-query invalidation. All pass. Unit tests add temporal boundaries,
timezone alignment, source conflicts, forbidden derived access, atomic imports,
anti-resurrection and inert prompt injection. Deletion is verified for managed
logical state/current files only; external copies and physical-media erasure
remain outside the declared barrier.

`scripts/verify.py` checks world answers through a separate explicit truth
table, replays candidate predictions, checks domain schemas and validates FND-01
payloads and linked bundles. Replay is not a new independent sample. A gitless,
network-denied source export uses existing read-only dependencies and has a
separate receipt. No fresh dependency installation or hosted CI is claimed.

FND-01 rejected the first metadata export because domain IDs contained `/` and
the exporter used an unsupported `oracle` arm kind. The rejected metadata is
preserved under `results/failures/contracts-v1`. A versioned correction script
maps portable IDs explicitly and labels the local diagnostic arm `classical`.
The frozen computational code, datasets and original outcomes remain unchanged.

## Acceptance and limits

Development delivery covers R01–R08 and T01–T10, with evidence mapped in
[acceptance](../docs/references/acceptance.md). Human review was explicitly
declined by the user. Programmatic independent world checks are complete;
independent human audit and open-ended answer adjudication remain deferred.
G04 therefore does not establish full human-audited research acceptance. The
software is an offline research artifact; production identity enforcement,
hosted retention, real personal histories and general model-memory quality
require a separately scoped qualification. No simulation or synthetic outcome
changes those limits.
