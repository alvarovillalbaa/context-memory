# Working in context-memory

Implement AI-05 only. Read README.md and docs/provenance/AI-05-context-memory.md.
This is an offline research library, not an identity provider or hosted service.
Callers supply trusted principal/tenant/scope; never connect real personal data.
FND-01 owns portable envelopes. Preserve temporal provenance and original runs.
Deletion must purge derived state; never put deleted plaintext in tombstones.
Freeze protocol, code and inputs in Git before final outcome analysis.
Run `PYTHONPATH=src:../research-contracts/src python3.12 -m unittest discover -s tests/unit`
and `git diff --check`. Tests use T2 synthetic fixtures. No service, provider,
database, new dependency or environment is needed. Respect Storage Guard.
