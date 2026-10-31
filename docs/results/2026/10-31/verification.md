# Verification and delivery receipt

The gitless source-export receipt binds local commit
`5908c26709f35ac6e62f66b08225311965fefbbc` and FND-01 commit
`0060f9af3a4158136b546f2b8ca195c49182d498`. It passed 30 T2 unit tests,
8,736 synthetic-row replays, 288 public diagnostic-row replays, eight lifecycle
cases, four domain schemas, CLI operations and 42 FND-01 envelopes with linked
bundle checks. Networking was denied by a Python audit hook. Temporary exported
sources and CLI state were removed. Existing dependency files were read-only;
no installation, provider spend or hosted CI occurred.

The private remote initialization had an independent README root. A normal
merge retained the authored README and both histories. `git diff --exit-code
5908c26 d440cc2` passed: the resulting tree exactly matches the verified source
tree. Later changes contain receipts/documentation only. The computational
freeze and outcome payloads are unchanged.

Own-code inspection checked temporal/access selection, lineage transitivity,
atomic import/storage behavior, completion barriers, provenance, gold separation,
failure accounting and source rights. No external or human review is claimed.
Human audit stays deferred by the user's instruction. The initial metadata
validation failures and exploratory pilot provenance limits are retained and
explained in the report.

Final publication and merge identity are recorded in `docs/release-status.json`.
Fresh installation, hosted CI, real-user histories, model-reader quality,
external copies and secure physical erasure remain unverified.

PR #1 was published against the private repository's initialized main. Exact-head
status and workflow queries returned no configured statuses/runs; no hosted-CI
success is claimed. The PR was mergeable with no base conflict. Branch-rules API
access returned the account-plan 403; no rule or visibility setting was changed.

Working-tree `git diff --check` passed. The complete PR whitespace check flags
three Markdown hard-break spaces in the byte-exact imported AI-05 source spec.
Those original bytes are preserved by its provenance hash. The same diff check
over all authored files (excluding that one immutable source snapshot) passed.
No test, CI check or whitespace configuration was disabled.

PR #1 merged at `2026-10-31T19:59:35Z`, merge commit
`ce91a5fc371e3a25c72e62b58821e349576e02a7`. Its Git tree
`158b2e312c0bd8236a0660e37c3e7d823b6a7d07` exactly equals accepted head
`8bd257ca390be4b12ae0925928a72456069ede64`. Local main fast-forwarded without
resets or history rewrites. A scoped comparison confirms source, experiments,
scripts, tests, schemas, protocols, benchmark, examples, results and reports are
byte-identical to the isolated verified revision. Only delivery receipts/docs
were added afterward. Branch metadata reported `protected: false`; ordinary
merge used an expected-head check and no administrator override.

The repository integration independently started automatic code/security
reviews on the earlier PR head. They were not configured merge gates and are
not claimed complete. No reviewer was requested by this task. The user's
human-review deferral remains recorded separately from those integrations.
