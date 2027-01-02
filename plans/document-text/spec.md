# Document text comparison contract

**Proposed for owner review.** The archive request calls for a deterministic
way to find equal text across publication formats. It explicitly includes
an alphanumeric comparison with collapsed spaces, and mail. These are the
documented goals. The profile names, thresholds, APIs and reader choices
below are proposals. Approve the requirements and protected checks before
implementation. Merging the plan does not record that approval.

## Requirements

### R1. Two views of one body

Keep the original size and SHA-256 separately. Extract once. Apply Unicode
NFC to the whole decoded body. Preserve case, accents, digits, word order
and repetitions. Do not stem, remove common words, sort or translate.

| Profile | Produce the exact string to hash |
| --- | --- |
| `text_v1` | Split on Python Unicode whitespace with `str.split()`. Join with one ASCII space. |
| `semantically_stripped_v1` | Keep each [Unicode alphanumeric character](https://docs.python.org/3/library/stdtypes.html#str.isalnum). Replace every other character with a space. Apply the same split and join. |

Treat punctuation as a boundary. `a-b`, `a—b` and `a b` agree. `ab` stays
distinct. Both apostrophe styles in `don't` give `don t`. Do not guess whether
a line-end hyphen joined two halves of a word. Record when stripping
removed symbols, marks still separate after NFC, format controls or
punctuation next to numbers. These can change meaning. Keep the original
extraction available for review through R6.

Hash the resulting UTF-8 bytes with SHA-256. Use lowercase hex. Add no
BOM, newline, profile prefix, path, MIME type or reader name. For each
profile record its ID, Unicode database version, UTF-8 byte count, count of
space-separated runs and digest. An empty result has a null digest and
zero counts. A failed extraction has null counts and digests. Neither matches.

**Protected check.** [vectors.json](./vectors.json) rows give the ID,
decoded input, expected `text_v1` and expected `semantically_stripped_v1`.
Check both strings, idempotence and digests independently. The UTF-8 bytes of
`The red kite 7` give `3c6c1c715faf61fca5c29796d6ddf7cee7e824c02ddac5b7809c07be0a1139b0`.

### R2. Compare only like evidence

A two-item request returns `comparison` with independent `same_bytes`,
`text_match` and `stripped_match` values. Each is true, false or null.
Compare available raw sizes and hashes separately. For text require two
complete, nonempty results with the same profile ID and Unicode version.
Use the byte count and digest as the lookup key within that group.
Different source formats and readers are expected. Record the reader,
version, options, body rule revision and warnings outside the key.

| Strongest available evidence | Report |
| --- | --- |
| `text_match` is true | `same_text` |
| Only `stripped_match` is true | `same_alphanumeric_sequence` |
| Both are false | `different_text` |
| No decisive comparison or conflicting evidence | `inconclusive` |

If identical bytes with identical settings disagree, report a reproducibility
error. If `text_match` is true and `stripped_match` false, report a contract
error. Do not group nulls. Flag fewer than eight stripped runs as `short`.
This is a review flag. A one-word match still reports the actual result.

**Protected check.** The pairs `-5` and `5`, `C++` and `C`, or `1.20` and
`1/20` agree only after stripping. Surface the loss flags. `Do not pay`
and `Do pay` differ. A changed URL can leave both text hashes equal.
Always report extraction limits. No match establishes equivalent meaning,
a shared work ID, faithful conversion or permission to suppress, replace
or delete anything. Keep existing byte-based decisions independent.

### R3. Define the body before hashing

- Decode TXT literally as strict UTF-8 with an optional leading BOM.
  Recognize BOM-marked UTF-16. Report other undecodable input. Do not use
  the current TXT-to-Markdown alias for this tool.
- Use installed readers for MD and its aliases (`markdown-smart`), HTML,
  HTM, XHTML, DOCX, ODT and RTF. Use the sandboxed Pandoc JSON writer.
  Traverse the typed body nodes in reading order. Do not hash JSON or
  scrape raw markup. Exclude metadata, head content, scripts, styles,
  attributes, comments, list markers and link destinations.
- Feed RTF bytes directly to the fixed RTF reader. Keep code pages,
  Unicode escapes and paragraph controls available to the parser. Check
  the RTF signature. Reject mislabeled containers and malformed groups.
  Never activate fields or embedded objects. Require a warning for content
  outside the projection. Use the same reader on direct RTF mail bodies.
- Keep headings, labels, paragraphs, quotes, list items, literal code,
  table cells in row order, captions and note text at its reference.
  Flatten inline formatting without adding spaces. Emit a boundary at
  each break, block, item and cell. Keep visible URL labels. Flag links,
  images, code and tables. Exclude image payloads and alt attributes.
  Do not fetch assets or strip page navigation by guessing.
- Report unsupported body nodes, unresolved includes or missing text as
  incomplete. Never substitute raw bytes, parser errors or a truncated prefix.
  The claim covers only the reader's body. Formatting, edits, embedded
  objects, signatures and hidden content need separate checks.

**Protected check.** Use actual readers on independent samples with
`Re<strong>en</strong>ter`, entities, rich link labels, identical titles
with different bodies, YAML, adjacent cells and literal TXT markup.
Assert exact expected text, word boundaries and omission flags.

### R4. A bounded, private MCP call

Propose `fingerprint_document_text(paths, source_format=None)` under
`@fs.scoped`. Accept 1–64 exact local paths in order, including literal
brackets. A single input may specify a known reader for an inspected
attachment with a neutral suffix. A contradictory signature wins over
any suffix or hint. Never infer a reader from arbitrary binary, mail,
JSON or an extensionless file. Reject globs and inline content.

For each input return its ordinal, status, byte evidence if available,
R1 profiles, R2 provenance and issue codes. No text, filenames, backend
stderr or absolute paths in results or logs. For two inputs add R2.
For example, `{"paths":["draft.md","print.docx"]}` compares two files.
One failed input does not lose the others. Reject invalid request shape
before any read. Preserve root, hidden, link, hydration and sandbox rules.
Use the same checked snapshot for byte and text evidence. Detect changes
before publishing. No persistent cache in v1.

Proposed ceilings are 32 MiB per source, 256 MiB per call, 64 MiB expanded
data per package, 16 MiB reader output per file and 30 seconds per reader.
Enforce limits during work. Bound memory and nesting. Count input bytes
before requesting hydration. Clean private scratch space on every exit.
Use `denied`, `unsupported`, `format_mismatch`, `changed`, `invalid`,
`limit`, `reader_unavailable`, `partial`, `no_text` or `ok`. Only `ok`
can supply text digests.

**Protected check.** Test limits at and beyond the boundary, missing readers,
corrupt and renamed inputs, changed sources, literal paths, denied reads,
untrusted includes and private error text. Preserve every previous
`pandoc_convert` and discovery check in the existing stdio session.

### R5. Fixed pages need a separate reader

The installed Pandoc has no PDF or PS reader. Evaluate a pinned
[pypdf text reader](https://pypdf.readthedocs.io/en/stable/user/extract-text.html)
in a bounded worker. This is the sole proposed new dependency. Keep PDF
engines out of Pandoc. Join page text with boundaries in page order.
Report total, visited and text-bearing pages. Keep headers, footers and
line breaks under R1. Flag uncertain layout and unknown text-layer origin.
A text layer alone cannot prove faithful reading order.

**Protected check.** A two-page text fixture matches a TXT control.
A page with no extracted words among text pages makes the result `partial`.
An image-only input returns `no_text` and `ocr_candidate`. Locked, malformed,
over-budget and incomplete files produce no matchable text. A PS signature
under a PDF name returns `format_mismatch`. Real PS returns `unsupported`
with a render-required reason. Never execute it or hash its program text.
If resource isolation cannot be enforced, leave PDF unavailable and record
the blocker. No silent fallback.

### R6. Show the exact text on request

Propose `export_document_text(path, profile, expected_source_sha256, output_path, source_format=None)`.
Reapply R3–R5 to one input. Require the original digest, a nonempty profile
and a new local TXT destination. Stage, verify the exact bytes against R1
and publish without replacement. Return a receipt with byte counts, source
and output digests, profile and reader details. Keep text off the wire.

**Protected check.** Check exact bytes including final whitespace. A stale
digest, denied destination, publish race, write failure or partial extraction
must leave existing files intact and publish no new output.

### R7. Interoperate with mail

Publish `text_profiles.py` and synthetic vectors together. Make the bounded
RTF entry point in `pandoc_body.py` usable without MCP or filesystem grants.
Pin those artifacts in `mbox_mcp` like the shared filesystem policy.
The mail server decodes MIME before calling the shared RTF reader.
Run the same samples without network access.
Version any rule change. Recompute into separate records. Never reinterpret
old mail hashes or compare different profile versions as equals.

**Protected check.** Compare TXT, Markdown, HTML, DOCX and RTF with plain,
HTML and RTF alternatives in one message. All three parts must each match
the document profiles once. Changing an attachment or target must
remain detectable outside the stripped hash. Demonstrate a changed number,
a divergent alternative and missing evidence. Check one verified attachment
against a loose document using the original payload digest.

## Constraints and delegated authority

Follow `AGENTS.md`, `mcp_fs_policy.py` and the existing conversion boundary.
After approval, change only the files and run the commands in the steps.
Use synthetic inputs. Escalate changes to semantics, limits, dependencies
or protected checks. Do not deploy or edit a peer from this plan.

## Acceptance and evidence

Record each gate, date, revision, skipped cases and results in its step.
Run all `levels.full` commands in `test-levels.toml` on the combined head.
Require hosted checks for that revision. Record the peer revision and
cross-server results separately before claiming end-to-end coverage.

## Exceptions and retirements

None. This proposal preserves the existing conversion and metadata contracts.
