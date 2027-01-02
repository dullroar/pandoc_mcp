---
gist: "Read me when: you need to match prose across documents, publication formats and mail."
---

# Find the same words across formats

**Proposed.** This plan adds no tools yet. Start with the
[comparison contract](./spec.md) and [26 synthetic examples](./vectors.json).

Look up candidates by `semantically_stripped_v1`. Compare `text_v1` to see
whether punctuation also agrees. Keep original bytes and their identity.
For example, `The red-kite 7.` and `The red — kite 7!` both yield
`The red kite 7`. A match is useful even if the second file has different
links, pictures or page layout. A reviewer still needs that evidence.

## Where the work belongs

- `pandoc_mcp` already selects document readers, enforces path restrictions
  and calls Pandoc in a sandbox. Extract the body here. Give the tool a
  document name so a PDF reader can follow the same contract.
- [mbox_mcp](https://github.com/dullroar/mbox_mcp) owns MIME decoding, body
  alternatives, quotes, Outlook containers and attachments. Its plan is named
  `document-text`. Share the profiles, a bounded RTF reader and fixed
  examples. Keep message text inside the mail server.
- `file_metadata` inspects file types, properties and PDF structure.
  `archive` verifies extracted bytes. Neither identifies works.
  The `text-match` plan in [orchestrator_mcp](https://github.com/dullroar/orchestrator_mcp)
  proposes `text_match_mcp` for passage alignment. It consumes verified
  local `text_v1` exports. No server starts a peer or imports a sibling.

## What determined the order

The saved 2027-01-01 suffix inventory had 1,544 MD, 1,322 HTML, 142 HTM,
251 DOCX, 176 TXT, 89 ODT and 80 RTF entries in the documents area.
These are filename counts. The separate structure review found PostScript
in two of 766 PDF-named files. It also found forms, signatures and attachments.
Test mismatches and partial evidence from the start.

On Pandoc 3.9 the Markdown reader changed straight quotes and `--` by
default. The HTML reader preserved them. Both `markdown-smart` and `html`
produced the original characters in JSON. Parse the body before stripping
punctuation. Otherwise link targets, markup and generated list markers can
change the words. The [conversion boundary](../../docs/design/delegate-conversion-to-pandoc.md)
still applies.

## Steps

| Step | Result | Needs |
| --- | --- | --- |
| [01](./steps/01-profiles.md) | Freeze the shared text rules and example bytes. | None |
| [02](./steps/02-readers.md) | Read literal text and structured document bodies. | 01 |
| [03](./steps/03-fingerprints.md) | Return bounded batch evidence and a two-file comparison. | 02 |
| [04](./steps/04-pdf.md) | Read PDF text layers and distinguish scans and PostScript. | 03 |
| [05](./steps/05-export.md) | Export the exact compared text to a new private file. | 04 |
| [06](./steps/06-handoff.md) | Verify real formats, mail examples and operator guidance. | 05 |

## Parallelism and verification

Run these steps in order. Mail can use the pinned module after step 01.
Neither suite needs the other service online. Run `python3 scripts/plan_preflight.py plans/document-text`
before execution. Each step has a focused gate. Changes to fixtures,
test modules or dependencies also require the full level in `test-levels.toml`.

## Limits and next decisions

- A different digest can mean changed page order, navigation or a repeated
  footer. Preserve those words. Do not infer different authorship.
- For PostScript, recognize the input and stop. A later isolated renderer
  must prove no external reads, bounded execution and page coverage on
  synthetic samples before an operator may hand a verified PDF to step 04.
  Keep both byte identities. Treat OCR as another distinct extraction.
- Next candidates include EPUB, RST and AsciiDoc. Test each reader before
  adding it. A legacy DOC or WPS needs a separately verified derivative.
  Tables of figures, slide notes, workbook formulas, source code and notebooks
  need their own tests of structure and function.
- `text_match.compare_passages` locates reused or edited passages between
  two revisions. `text_match.match_passage_bundle` handles a private mail
  selection. Both report ranges. Keep whole-body evidence separate.
