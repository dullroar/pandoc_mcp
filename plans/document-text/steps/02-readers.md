---
id: 02-readers
status: pending
depends_on: [01-profiles]
touches:
  - document_text.py
  - pandoc_body.py
  - tests/test_document_text.py
  - server.py
lane: none
requirements: [R1, R3, R4]
gate: python3 -m unittest -v tests.test_document_text
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Extract the ordered body from a checked input

Use the existing format table, trusted Pandoc selection, `_arguments` and
`--sandbox`. Keep `_convert` behavior intact. Read an immutable bounded
snapshot. Prefer the existing library path. If it cannot enforce time and
output limits, use its resolved Pandoc executable in a bounded child with
fixed arguments. Never accept options or filters from the input.

Keep the bounded Pandoc call and body projection in `pandoc_body.py`.
Expose `read_rtf(data: bytes)` for mail. It accepts no caller flags, file
paths or output destinations. Test a CP1252 escape, a Unicode dash with
fallback, paragraph boundaries, inline styles and a broken stream. Record
the module revision and reader version for the mail plan.

Implement the literal and structured readers in R3. Walk named JSON nodes
and check the API version. Keep block boundaries distinct from inline
formatting. Treat unknown content as partial. Check package expansion
limits before parsing. Use 01 for both projections.

Run each named reader on synthetic inputs. Include a quoted `--`,
a marker inside a word, code, a link with a changed target, a missing
asset, a table, a footnote and a document with only metadata. Check the
actual strings. An unavailable required test reader is a failure.

## Record

Record the command, revision, date and result above. Keep the gate intact.
If interrupted, record the remaining work below.

## Resume notes

None.
