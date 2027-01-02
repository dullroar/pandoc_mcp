---
id: 04-pdf
status: pending
depends_on: [03-fingerprints]
touches:
  - requirements.txt
  - document_text.py
  - pdf_text.py
  - tests/test_pdf_text.py
  - tests/test_stdio.py
lane: none
requirements: [R2, R4, R5]
gate: python3 -m unittest -v tests.test_pdf_text tests.test_stdio
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Add bounded PDF text extraction and PostScript refusal

First demonstrate a page, memory, output and timeout limit for the PDF
worker on each supported platform. Test termination and cleanup. Document
any unavailable platform. Only then pin the reviewed reader in
`requirements.txt`. Never pass a PDF or PS to a Pandoc engine.

Use tiny synthetic PDFs for normal, mixed, empty, rotated, encrypted and
malformed pages. Check order, page counts, layout warnings and the R5
statuses. Test the same PostScript header under PS, TXT and PDF names.
Prove no interpreter ran. Add one real pair to the existing stdio session.
Preserve `list_pandoc_formats` as a report of Pandoc itself.

## Record

Record the command, revision, date and result above. Keep the gate intact.
If interrupted, record the remaining work below.

## Resume notes

None.
