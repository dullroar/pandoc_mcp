---
id: 05-export
status: pending
depends_on: [04-pdf]
touches:
  - server.py
  - document_text.py
  - tests/test_text_export.py
  - tests/test_stdio.py
lane: none
requirements: [R1, R4, R6]
gate: python3 -m unittest -v tests.test_text_export tests.test_stdio
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Export only the bytes the user selected

Add the separate R6 write tool and extend the registration test. Use
the same checked reader and profile module. Require an approved output
root and use `fs.publish` with a private staged file. Reject aliases
and existing targets. Verify the staged digest before publication.

Test both profiles through stdio. Compare output bytes to the independent
fixture. Test source mutation, bad profile, empty output, output collisions,
denied roots, failed writes and concurrent creation. Check scratch cleanup,
unchanged originals and private error handling. Leave `pandoc_convert` alone.

## Record

Record the command, revision, date and result above. Keep the gate intact.
If interrupted, record the remaining work below.

## Resume notes

None.
