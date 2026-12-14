# Temporal admission migration

Last updated: 2026-11-16

Use [the named opt-in profile](../../successors/temporal-admissibility-v1/README.md)
when the original memory engine must not silently discard timestamp precision.
An invented observation published/observed eight tenths of a microsecond after
the knowledge cutoff is returned by the old engine, and the corresponding
valid-from counterexample is also returned. The new profile refuses those
unsupported timestamps before state use or mutation. It also refuses malformed
offset fields instead of accepting their normalized value.

This is a stronger acceptance boundary, with original 0.1.0 record/bundle
shapes retained. It is not a package-wide upgrade. Existing consumers continue
using the old API until explicitly choosing `AdmissibleMemory` and its `read`.
Retain old inputs/results, inspect rejected timestamp provenance, and create a
new explicitly corrected source when necessary; do not round timestamps in
place or overlay a recovered store. Exactly representable microsecond values,
zero extensions and equivalent signed offsets are preserved.

Both incoming data and every active stored event are checked. Refusal does not
repair, purge or delete unsupported records, even for lifecycle requests.
The JSON guard also preserves interrupted replacement files on refusal.
The profile checks local consistency only: it does not authenticate caller,
storage, source priority, labels or policy; extend retention to external copies;
or prove arbitrary precision, current-policy validity of old bundles or a
latency guarantee. Existing selector/export semantics otherwise remain.

The first source-bound diagnostic and compatibility replay use only exposed
invented records. The original 22 frozen paths and first scientific outcomes
remain unchanged; zero new empirical observations and zero independent
confirmatory units are claimed.
