# Pilot and freeze decisions

The initial four-story pilot attempted 1,248 scheduled rows with zero provider
calls. Structured temporal selection and refreshed summaries both answered all
three temporal cases per story correctly: paired difference zero, story SD zero.
The normal-approximation calculation gives one story after flooring at one;
this is degenerate synthetic variance, not evidence of high statistical power.
Keep the predeclared cap of 24 main stories and report uncertainty as conditional
on this generator. Do not infer a five-point population effect from zero pilot
variance. Half the final stories use the held-out longer-history/update regime.

The initial pilot was run from uncommitted source, and its execution revision
alone cannot reconstruct that source. Its original outcomes remain in
`results/pilot-initial`. They informed only this exploratory decision. A second
pilot will run after a source commit to establish complete provenance. A pure
optimization precomputes the constant policy fingerprint once per dataset;
it does not change retrieval or answers. The first public pilot is also
exploratory and is retained unchanged.

The public diagnostic retains one pilot conversation and three disjoint main
conversations from the pinned LoCoMo subset. The deterministic sentence reader
is deliberately weak; exact answer matches and evidence recall are separate.
No answer gold or evidence ID enters candidate retrieval. An unbudgeted oracle
passes annotated evidence to the same reader only as a diagnostic intervention.

Human review was explicitly declined in the user request. The implementation
and fixed synthetic answers will receive a separate programmatic world check;
no human audit, external replication, hosted-model study or full human research
acceptance will be claimed. Vector/hybrid retrieval is capability-unselected;
the spec permits beginning with fewer explicit approaches.

Storage Guard measured 24.6 GiB available against the 30 GiB reserve and rejected
the preflight. No environments, dependency installs, large worktrees, databases,
builds or model downloads were created. Source, fixtures and bounded JSON
evidence use the existing workspace; validator dependencies are read read-only
from an already installed environment. No storage exception is claimed.
