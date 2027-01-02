---
id: 06-handoff
status: pending
depends_on: [05-export]
touches:
  - README.md
  - server.py
  - tests/test_stdio.py
  - tests/test_document_handoff.py
  - tests/fixtures/document_handoff.json
lane: none
requirements: [R1, R2, R3, R4, R5, R6, R7]
gate: python3 -m unittest -v tests.test_document_handoff tests.test_stdio && python3 scripts/check_context.py
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Give document and mail readers the same reference cases

Publish fixed expected results for the R7 pairs. Include literal TXT,
plain, HTML and RTF alternatives, an inline style change, an entity, a
changed target and an attachment with known bytes. Test the document
side against the shared strings and a PDF sample. Do not import mail
code. The mail plan tests MIME decoding and the actual paired run.

Document reader coverage, profile IDs, losses, a batch, a pair and a
private export. Put intent, supported formats, loss warnings and a
minimal pair in the MCP tool descriptions. Test discovery for an agent
asking whether a PDF and DOCX contain the same words. Show the verified
`text_v1` export route to `text_match.compare_passages` when they differ.
Explain how to verify a neutral-suffix attachment from
`mbox`. Require fresh tool discovery and a private execution policy before
routing new contracts through `orchestrator`. Point to the companion
plan. Record the fixture revision and full gate results. Report pending
peer validation separately.

## Record

Record the command, revision, date and result above. Keep the gate intact.
If interrupted, record the remaining work below.

## Resume notes

None.
