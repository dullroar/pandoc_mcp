---
gist: "Read when: changing conversion arguments, source handling, glob/bulk behavior, or tempted to convert with an LLM or Python formatter."
---

# Delegate conversion to Pandoc

**Decision.** Pandoc performs mechanical conversion through pypandoc. The agent selects formats and options and reviews the output. The server accepts a small set of formatting options and checks reference documents like other inputs. Pandoc runs with `--sandbox` because document content can refer to other files. Filters and PDF engines can access files outside the sandbox, so the server rejects them. Raw text requires an explicit source format.

**File selection.** The server expands globs and checks the output names before conversion. It escapes each selected path because `pypandoc.convert_file` can expand a glob again. Without this step, a file named `part[12].md` can supply the wrong content when `part1.md` exists. Keep the [stdio checks](../../tests/test_stdio.py) for both literal names and patterns. Check the converted content as well as the output names.

**Boundary.** No promise of semantic equivalence across formats; callers must review output, especially where the target cannot represent source features.
