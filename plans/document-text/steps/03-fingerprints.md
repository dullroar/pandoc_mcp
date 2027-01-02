---
id: 03-fingerprints
status: pending
depends_on: [02-readers]
touches:
  - server.py
  - document_text.py
  - tests/test_document_text.py
  - tests/test_stdio.py
lane: none
requirements: [R1, R2, R3, R4]
gate: python3 -m unittest -v tests.test_document_text tests.test_stdio
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Expose batch fingerprints and pair results

Register `fingerprint_document_text` in `server.py`. Use `_path` and
`@fs.scoped` on exact paths. Never re-expand a selected file as a glob.
Check signatures and file identity around the read. Apply the R4 budgets
across the call. Retain input order and independent failure codes.

Extend the exact registration assertion in `StdioTest.check_stdio` and
reuse its session. Test one, two and mixed inputs. Include a filename
with brackets beside its pattern match, a missing reader, a malformed
item followed by a success, a file changed mid-read and an online-only
denial. Prove the hashes come from the selected content. Verify the
response and error streams omit a private marker. Keep old tests intact.

## Record

Record the command, revision, date and result above. Keep the gate intact.
If interrupted, record the remaining work below.

## Resume notes

None.
