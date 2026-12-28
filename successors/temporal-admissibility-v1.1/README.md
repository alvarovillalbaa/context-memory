# Strict clock admission

`ai05-temporal-admissibility/1.1.0` checks clock fields before calling the
bound owner parser. It accepts hours 00–23 and minutes and seconds 00–59.
The offset syntax and exact microsecond checks carry forward from v1.0.
The profile keeps the owner API, storage format, and temporal provenance.

Use the new profile with the original memory engine on the source path.

```sh
PYTHONPATH=src:successors/temporal-admissibility-v1.1 python3.12 -m unittest discover -s successors/temporal-admissibility-v1.1/tests
PYTHONPATH=src:successors/temporal-admissibility-v1.1 python3.14 -m unittest discover -s successors/temporal-admissibility-v1.1/tests
```

The [regression protocol](protocol.md), tests, and source were committed and
pushed before execution at
[`7ac83c93da03d542f6699c781009fe008bfb15fd`](https://github.com/alvarovillalbaa/context-memory/commit/7ac83c93da03d542f6699c781009fe008bfb15fd).
Python 3.12.14 and 3.14.7 each passed all 11 synthetic tests from a source
export of that commit, with zero skips. They cover clock normalization,
valid offsets, precision, storage rollback, and request binding.

The [v1.0 profile and its results](../temporal-admissibility-v1/README.md)
remain historical. The new Git freeze and results apply to the v1.1 contract
regressions. They do not establish a preregistration date for the v1.0 study.
