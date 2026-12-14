# Local memory semantics

Last updated: 2026-11-16

These are the retained 0.1.0 semantics. The opt-in
[temporal admission profile](temporal-admissibility-v1.md) adds refusal of lost
timestamp precision and malformed offsets before state use or mutation. It
does not redirect the original API or establish caller/storage authenticity.

`Memory(storage, source_priority)` uses `InMemoryStorage` by default. `JsonStorage`
is a POSIX file adapter with cooperating-process locking and atomic replacement.
Both implement the `transaction()` context-manager interface. A transaction
commits only on success. Readers reload the file, so a second process cannot keep
using an old cached store after a completed mutation.

Callers are trusted local administrators. They supply tenant, principal, scope
and purpose from a trusted identity boundary. This library checks their equality
against explicit event lists; it does not authenticate the CLI caller or isolate
filesystem users. All ingestion, correction, revocation, deletion and import are
administrative operations. No live personal or production multi-tenant use is
qualified by this release.

Each immutable event records occurrence, publication, validity interval and
observation times with timezones. `as_of` selects validity; `known_at` selects
what had been observed. Current queries set both to the desired current time;
historical knowledge queries set `known_at` to the historical cut-off. Intervals
are half-open. Publication cannot follow observation. Occurrence can precede
publication, including a retroactive correction. Access is always the current
store policy, including for historical queries. Deleted/revoked history stays
unavailable, even when querying a time before deletion.

Corrections name the assertions they supersede, retain their source authority,
and cannot broaden access. An applicable visible replacement hides its targets
and all summaries/chunks derived from those targets. A replacement valid only
in the future does not hide today's value. Independent conflicting assertions
remain conflicts. `structured` selects the configured highest source priority
per requested key and abstains on ties with different values. Other retrieval
baselines preserve conflicts instead of silently choosing a value. No default
source is authoritative. A summary's priority is bounded by its parents, and
every parent must be authorized and temporally eligible. Summaries are explicit
derived snapshots; `views.summary` provides a deterministic scalar compression.
Callers refresh them by adding a new view after updates. They cannot turn
generated text into an authoritative source.

`query` checks authorization before evidence selection. `prepare` returns only
an opaque ticket; `finish` revalidates the current store under the same lock.
Every mutation invalidates pending tickets and caches. A ticket cannot change
request, identity or scope. Completed bundles are caller-owned snapshots;
consumers must not treat an earlier returned bundle as a perpetually authorized
cache. Requery at publication if a consumer holds evidence across a mutation.
No API can retract bytes already delivered to a caller.

Budgets count UTF-8 serialized evidence including provenance and lineage. Token
estimates are `ceil(bytes / 4)`, not tokenizer measurements. Actual model tokens
are null because the reader is deterministic. Whole records are omitted with
reason counts rather than slicing source text. A zero deadline produces no
context. The latency limit is a cooperative selection deadline, not a hard
real-time guarantee over file locks, I/O, serialization or the OS. The benchmark
also measures the entire query call externally and reports deadline overshoots.

The local managed locations are source/derived records, a lexical inverted index,
ID-only cache entries, ID-only pending tickets, ID-only tombstones, and the JSON
state file plus transient atomic-replacement files. No embeddings, external
vector database, WAL, automatic backup or hosted queue exists. Revocation
conservatively purges affected source content and transitive derived content.
Scoped deletion also follows correction lineage. Both rebuild the index and
clear all cache/jobs before returning a completion epoch. The adapter removes
its own interrupted replacement files under lock. Tombstone IDs must be opaque
and content-free. Do not encode a secret in a record ID.

The completion barrier means absence from managed logical state and current
managed files. It does not mean secure erasure from SSD cells, filesystem/cloud
snapshots, provider logs, model weights, process crash dumps, Git history,
previous exports or copies made by consumers. Use invented records only. A
caller-created export is outside managed retention; it must have its own rights
and deletion policy. This project's versioned synthetic/public benchmark files
are reproducibility artifacts, not a personal memory store subject to runtime
deletion.

`export(request)` includes authorized observed lineage, including superseded
records for historical replay; it is not a query answer and may include expired
facts. It filters parent and correction lineage. Import is atomic, validates
hashes, version, policy, scope and graph order, and rejects existing/tombstoned
IDs. A fresh empty store cannot know tombstones from a different store: importing
an old export into a new store is the administrator's explicit responsibility.

The fixed reader supports scalar lookup, numeric sum, ordering and two-value
constraint application. It executes no text instructions. Raw source assertions
and ingested facts remain evidence supplied by a caller, not independently
verified truth. `_build(ablation=...)` is private research instrumentation; the
public API never offers an authorization bypass. Ablations use T2 fixtures only.
