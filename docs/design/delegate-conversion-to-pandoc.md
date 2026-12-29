---
gist: "Read when: changing conversion arguments, source handling, glob/bulk behavior, or tempted to convert with an LLM or Python formatter."
---

# Delegate conversion to Pandoc

**Decision.** Mechanical document conversion goes to Pandoc through pypandoc, not to an LLM or a Python formatter. The agent keeps responsibility for selecting formats, flags, and post-conversion review. The server accepts a small set of formatting options and checks reference documents like other inputs. Pandoc runs with `--sandbox` because document content can refer to other files. Filters and PDF engines can access files outside the sandbox, so the server rejects them. File and text sources are supported, with an explicit source format required for raw text. File globs expand inside the server and output extensions derive from the target format, so bulk conversion is one logical operation.

**Boundary.** No promise of semantic equivalence across formats; callers must review output, especially where the target cannot represent source features.
