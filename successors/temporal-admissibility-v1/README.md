# Strict temporal admission

Last updated: 2026-11-16

`ai05-temporal-admissibility/1.0.0` is an opt-in offline acceptance profile over
the immutable AI-05 0.1.0 memory engine and wire records. The old parser can
silently truncate nonzero sub-microsecond fractions: an observation at
`.0000009Z` becomes visible at a `.0000001Z` cutoff. The same issue affects
valid-from selection. It also normalizes malformed `+00:60` to `+01:00`.
These are exact invented counterexamples, not population sensitivity data.

The profile requires date/time strings with explicit `Z` or signed `HH:MM`
offsets, separately bounds offset hours/minutes, and admits fractional digits
after position six only when they are all zero. It preserves strings and
equivalent aware instants without rounding. Calendar/clock checks and
microsecond comparison remain with the pinned original engine. RFC3339
[section5.6](https://www.rfc-editor.org/rfc/rfc3339#section-5.6) defines separate
offset fields; Python [datetime](https://docs.python.org/3.12/library/datetime.html)
uses microsecond resolution. This is an explicit supported RFC3339-shaped
subset, not a complete ISO8601 parser, leap-second model or nanosecond engine.
The original `-00:00` string is preserved; RFC3339
[section4.3](https://www.rfc-editor.org/rfc/rfc3339#section-4.3) distinguishes
unknown local offset from a known UTC instant.

From this repository in an existing Python environment:

```sh
PYTHONPATH=src:successors/temporal-admissibility-v1 python -m unittest discover -s successors/temporal-admissibility-v1/tests -q
PYTHONPATH=src:.:successors/temporal-admissibility-v1 python successors/temporal-admissibility-v1/study.py --check
```

```python
from temporal import AdmissibleMemory, read

memory = AdmissibleMemory(source_priority={"approved":10})
memory.ingest(invented_events)
request_bundle = memory.query(request)
answer = read(request_bundle, request)
```

Every stored event is checked before use or mutation. Unsupported incoming or
stored timestamps fail before ingest, correction, query/ticket, import/export,
footprint or lifecycle operations can commit. The guarded adapters support only
the two pinned owner storage types. JSON state is validated before interrupted
replacement cleanup, so refusal preserves unsupported state and interrupted
bytes. Ordinary successful operations retain cooperating-process POSIX locks,
atomic replacement and the original logical purge behavior. Administrators
must inspect and explicitly resolve old unsupported data; the profile never
rounds, repairs or deletes it. It is not a new storage authentication boundary.

The versioned reader requires the exact request hash, admitted item timestamps
and original eligibility checks before calling the fixed reader. This is local
consistency, not caller authentication or proof that a completed bundle remains
authorized after a later mutation. Requery at publication when state may change.
Original selector/export semantics otherwise remain; admission does not fix all
possible memory errors or verify policy/source truth. Whole-state checks add
work, with no new hard latency or total-work bound.

The original source, schemas, protocol and first null/public outcomes are
unchanged. [Protocol](protocol.json) and [source freeze](freeze.json) bind the
exposed T2 diagnostics and retained invented-story replay. The freeze is a local
hash seal after same-team source review, not a committed preregistration or
human audit. The [first result](results/diagnostics.json) retains both future
leaks and the offset anomaly, plus exact non-timing replay of all 8,736 original
invented rows. Public/personal datasets are not loaded by this runner.
`study.py --out NEW.json` refuses overwrites. Later computational changes require
a new version retaining these first source and outcome bindings.
The canonical [verification receipt](../../docs/results/2026/11-16/temporal-admissibility-v1-verification.json)
records tests, source/input hashes, original preservation and proof limits.
