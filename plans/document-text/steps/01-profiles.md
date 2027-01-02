---
id: 01-profiles
status: pending
depends_on: []
touches:
  - text_profiles.py
  - tests/test_text_profiles.py
  - tests/fixtures/document_text.json
lane: none
requirements: [R1, R2, R7]
gate: python3 -m unittest -v tests.test_text_profiles
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Freeze both profiles in one dependency-free module

Implement [R1 and R2](../spec.md) for a decoded string. Keep file selection,
MCP, MIME and Pandoc outside this module. Return the canonical strings to
the caller in memory. Keep them out of serializable results and exceptions.

Copy [the vectors](../vectors.json) unchanged into the named fixture so
tests survive plan archival. Assert the expected UTF-8 bytes, byte counts,
digest, version, run count and loss flags. Cover missing, empty, short,
incompatible and contradictory results. Test repeated calls and different
line endings. No locale, network or downloaded data may affect results.

Record the Git revision and file digests for the mail maintainer. Run the
full level before merging the shared fixture.

## Record

Record the command, revision, date and result above. Keep the gate intact.
If interrupted, record the remaining work below.

## Resume notes

None.
