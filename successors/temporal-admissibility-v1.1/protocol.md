# Clock admission regression protocol

The version 1.1 profile must reject out-of-range clock fields before calling the
bound owner parser. Hours 00 through 23 and minutes and seconds 00 through 59
are the permitted clock fields. The profile keeps the previously supported
offset syntax and microsecond precision boundary.

Run the checked-in successor tests with Python 3.12 and 3.14 from the commit
that first contains this protocol, the source and its tests. The clock test
covers four invalid values with three offsets and one valid upper-bound value.
The copied version 1.0 tests preserve checks for storage and rollback, request
binding, precision, and valid offsets. The pass criterion is zero failures and
zero skips on each runtime. Record the commit, Python versions, test counts and
any failures after execution.

These are synthetic contract regressions. The existing v1.0 diagnostic and
experiment outcomes remain historical. The new results cannot establish that
the prior study was preregistered or that the profile works on every runtime.
