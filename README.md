# pandoc-mcp

For the conversion-boundary design and constraints, see [docs/design/](docs/design/README.md).

**Author:** Jim Lehmer  
**License:** MIT

A simple [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) server that exposes [pandoc](https://pandoc.org/) document conversion as an MCP tool, via the [pypandoc](https://github.com/JessicaTegner/pypandoc) library. Connect it to any MCP-compatible LLM client (Claude Desktop, Claude Code, etc.) and ask the LLM to convert documents in plain English — no pandoc CLI knowledge required on your part.

When this MCP server is available, agents should prefer `pandoc_convert`
for document format conversion instead of attempting large conversions in-model.
The model should use its own reasoning for selecting formats, flags, and
post-conversion cleanup, but should delegate the mechanical conversion step
to pandoc whenever possible.

---

## Reasons to Use

1. Token/cost savings

For long conversions, the model should not be the conversion engine. It should be the coordinator, reviewer, and repair layer.

2. Determinism

Pandoc gives repeatable output. The LLM can then answer: “Did the conversion preserve structure?” rather than inventing a conversion ad hoc.

3. Local privacy

Documents do not need to be pasted wholesale into a chat merely to convert formats, assuming the MCP host can pass local file paths.

4. Better promptable workflow

“Convert this HTML to GFM, no wrapping, save beside the original” is much friendlier than remembering pandoc -f html -t gfm --wrap=none.

5. Agentic pipeline building

This becomes a Lego brick: convert → lint → summarize → diff → package → publish.

6. Built-in bulk operations — no loops needed

`pandoc_convert` accepts a glob pattern for `source`. Supply a directory path as `output_file` and the tool converts every matched document internally. The LLM makes one tool call instead of N.

---

## Build a local trip archive

Start with local copies of OneDrive files, a DOCX export from Google Docs
and a Google Takeout ZIP of Google Photos. The servers work on local files.
They do not sign in to cloud accounts or sync them.

Register the servers you need as separate stdio entries in one MCP host.
Use each project's setup instructions. The host calls the tools in sequence
and passes file paths between them. Keep originals, extracted files and
derivatives in separate directories. Check each server's permitted roots with
`list_roots` where available. For example, the ZIP output directory must be
within the photo server's input roots for it to read extracted photos.

| Server | Role in the archive |
| --- | --- |
| [archive_mcp](https://github.com/dullroar/archive_mcp) | Review a ZIP extraction plan, then extract and verify the selected files. |
| [metadata_mcp](https://github.com/dullroar/metadata_mcp) | Inspect files and compare selected metadata before and after conversion. |
| `pandoc_mcp` (this server) | Convert a travel journal from DOCX to Markdown. |
| [vips_mcp](https://github.com/dullroar/vips_mcp) | Make photo thumbnails and check their dimensions and orientation. |
| [ffmpeg_mcp](https://github.com/dullroar/ffmpeg_mcp) | Probe video and audio files and make viewing or listening copies. |
| [gpx_mcp](https://github.com/dullroar/gpx_mcp) | Validate GPX tracks and summarize distances and times. |
| [mbox_mcp](https://github.com/dullroar/mbox_mcp) | Inspect a limited set of messages from a Takeout mailbox and export selected mail locally. |

For a Google Docs journal, check for a DOCX reader and a Markdown writer
with `list_pandoc_formats`. Inspect the DOCX export and record the title
and creator if available. Use `--standalone` to include document metadata
in the Markdown output. The default fragment can omit both fields.

```json
{"source":"journal.docx","to":"markdown","output_file":"journal.md","extra_args":["--standalone"]}
```

Compare the headings and links with the export. Follow the
[archive handoff](#archive-format-handoff) to check the title and creator.
Record any missing or unverified fields.

## Bulk Operations

With `source_is_file=True`, pass a glob pattern as `source` and a directory as `output_file`. The server expands the pattern and writes each result to that directory. Use `**` to search subfolders, as in `docs/**/*.md`.

```python
# Convert every Markdown file to standalone HTML — one call, no loop
pandoc_convert("docs/*.md", to="html5", output_file="html/", extra_args=["--standalone"])

# Convert every HTML file to GitHub-Flavored Markdown — one call, no loop
pandoc_convert("site/*.html", to="gfm", output_file="markdown/", extra_args=["--wrap=none"])

# Convert every RST file to Word — one call, no loop
pandoc_convert("reports/*.rst", to="docx", output_file="word/")
```

A glob requires an output directory even if only one file matches. Brackets can be part of a pattern or a literal file name.

- If `part1.md` or `part2.md` exists, `part[12].md` selects those matches. It skips the file named literally `part[12].md`.
- If neither matches, the server tries the exact path `part[12].md` as a single file. In this case, specify an output file name or omit it for text output. This fallback does not apply to patterns with `*` or `?`.
- A broader pattern such as `part*.md` selects all three files when present. The server passes each match to Pandoc as a literal path.

The server puts all outputs in one directory, even for inputs from different subfolders. If two inputs produce the same output name, the whole batch stops before writing. This check ignores case and treats canonically equivalent Unicode names as equal. The server also rejects a batch if an output path is an input path.

The server creates the batch directory if needed. It uses the `to` format to choose the output extension (e.g. `gfm` → `.md`, `docx` → `.docx`, `html5` → `.html`). Once conversion starts, each file can succeed or fail independently. Check each result line for `Written to` or `Error:`. A later failure leaves earlier outputs in place.

---

## Favorite Sample Workflows

HTML → GitHub-Flavored Markdown:

    to: gfm
    extra_args: ["--wrap=none"]

Markdown → standalone HTML:

    to: html5
    extra_args: ["--standalone", "--toc"]

Markdown → docx with reference template:

    to: docx
    output_file: draft.docx
    extra_args: ["--reference-doc=template.docx"]

---

## Tools

### `pandoc_convert`

Call `list_roots()` to find authorized local folders. Relative paths start at home.
Set `input_root` or `output_root` to a narrower directory for one call.
Host administrators can set `PANDOC_MCP_INPUT_ROOT` and `PANDOC_MCP_OUTPUT_ROOT` to restrict access.

The server uses [Pandoc's sandbox](https://pandoc.org/MANUAL.html#option--sandbox).
Documents cannot implicitly read local includes or linked images.
Use a separate destination. The server replaces existing outputs after conversion.
It rejects custom readers, writers, filters, defaults files, PDF engines and directory writers.
The sandbox cannot control all file access from those features.

| Parameter | Type | Default | Description |
|---|---|---|---|
| `source` | `str` | required | File path (if `source_is_file=True`) or raw document text |
| `to` | `str` | required | Output format, e.g. `gfm`, `html5`, `docx`, `rst`, `latex` |
| `source_format` | `str` | auto for files | Required for inline text. For a file, the server can infer the format from the extension. |
| `source_is_file` | `bool` | `True` | `True` = source is a path; `False` = source is inline text |
| `output_file` | `str` | none | For a single conversion, use a file in an existing folder. Omit it to return text. Use a file for binary output such as DOCX. For a glob, use a directory. |
| `extra_args` | `list[str]` | none | Allowed Pandoc options, e.g. `["--wrap=none", "--toc", "--standalone"]` |

Allowed options include `--standalone` (`-s`), `--toc` (`--table-of-contents`),
`--number-sections`, `--strip-comments`, `--preserve-tabs`, `--ascii`, `--no-highlight`,
`--wrap=auto|none|preserve`, `--markdown-headings=atx|setext`, `--columns=1..9999`,
`--toc-depth=1..6`, and `--eol=lf|crlf|native`. Use `--reference-doc=PATH` with a local
DOCX, ODT or PPTX file in the selected input folder. Inline text defaults
to LF on all platforms. Set `--eol=crlf` or `--eol=native` to override it.
File output keeps Pandoc's native default unless you specify `--eol`.

### `list_pandoc_formats`

Returns built-in input and output formats for sandboxed conversion. Set `archive_only=true` for a JSON map of installed archive readers and
writers. Check both directions. A reader does not guarantee an output format.
See [the archive handoff](#archive-format-handoff).

---

## Requirements

- Python 3.11 or later for MCP SDK v2
- Python packages from `requirements.txt`. The `pypandoc_binary` wheel includes
  Pandoc with embedded data files for sandboxed DOCX, ODT, PPTX and EPUB output.
  On upgrade, remove the old `pypandoc` package before installing the wheel.
  You can set `PYPANDOC_PANDOC` to a trusted executable with equivalent sandbox and data support.

---

## Installation

On Linux or macOS, run these commands in Bash.

```bash
git clone https://github.com/dullroar/pandoc_mcp.git
cd pandoc_mcp
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

On Windows, run these commands in PowerShell.

```powershell
git clone https://github.com/dullroar/pandoc_mcp.git
Set-Location pandoc_mcp
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Use absolute paths to the virtual environment and script in the client.
For the `python` and `mcp` examples below, activate that environment first
with `source .venv/bin/activate` in Bash or `.\.venv\Scripts\Activate.ps1`
in PowerShell.

---

## MCP client configuration

### Claude Desktop

Add the server to `claude_desktop_config.json`. Look in `%APPDATA%\Claude`
on Windows or `~/Library/Application Support/Claude` on macOS.
Replace the example paths.

On macOS, use the virtual environment's Python executable.

```json
{
  "mcpServers": {
    "pandoc": {
      "command": "/path/to/pandoc_mcp/.venv/bin/python",
      "args": ["/path/to/pandoc_mcp/server.py"]
    }
  }
}
```

On Windows, use escaped backslashes in JSON.

```json
{
  "mcpServers": {
    "pandoc": {
      "command": "C:\\path\\to\\pandoc_mcp\\.venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\pandoc_mcp\\server.py"]
    }
  }
}
```

Restart Claude Desktop and check for `list_roots`, `list_pandoc_formats`
and `pandoc_convert` on the Pandoc server.

### Claude Code

Register the server with the interpreter from its virtual environment. Use
absolute paths so the command works from outside the server checkout.

On Linux or macOS:

```bash
claude mcp add pandoc -- "/path/to/pandoc_mcp/.venv/bin/python" "/path/to/pandoc_mcp/server.py"
```

On Windows, run this in PowerShell:

```powershell
claude mcp add pandoc -- "C:\path\to\pandoc_mcp\.venv\Scripts\python.exe" "C:\path\to\pandoc_mcp\server.py"
```

Verify it registered:

```bash
claude mcp list
```

To remove it later:

```bash
claude mcp remove pandoc
```

### HTTP/SSE mode (for other MCP clients)

By default the server uses stdio. Pass `--transport sse` to start an HTTP/SSE server instead:

```bash
python server.py --transport sse
# Listening on http://127.0.0.1:8000/sse
```

Optional flags:

| Flag | Default | Description |
| --- | --- | --- |
| `--transport` | `stdio` | `stdio` or `sse` |
| `--host` | `127.0.0.1` | Bind address |
| `--port` | `8000` | Bind port |

Use the command-line flags to set the SSE host and port.

Any MCP client that speaks HTTP/SSE (VS Code extensions, the MCP Inspector, or custom agents) can connect to `http://127.0.0.1:8000/sse`.

The server has no command-line option for authentication. Keep the SSE endpoint local. For a remote demo, restrict the input and output roots and put an authenticated gateway in front of the server.

---

## Example prompts

Once connected to a Claude client, you can ask naturally:

- *"Convert report.html to GitHub-Flavored Markdown and save it as report.md. Disable line wrapping."*
- *"Convert all the HTML files in site/ to Markdown and put them in markdown/. Disable line wrapping."*
- *"Turn this Markdown text into a standalone HTML page with a table of contents."*
- *"Convert draft.md to a Word document using my template.docx as the reference doc."*
- *"Convert all the Markdown files in drafts/ to Word documents and put them in word/."*
- *"What output formats does pandoc support on this machine?"*
- *"Convert all the content I just pasted (it's reStructuredText) to plain Markdown."*

The LLM translates your plain-English request into the appropriate `pandoc_convert` parameters — you don't need to know pandoc flags or format names.

---

## Testing with the MCP Inspector

```bash
mcp dev server.py
```

This opens a browser-based inspector where you can call tools manually and inspect inputs/outputs before wiring up a full client.

## Build and test with Docker

Use a Docker engine for Linux containers. The test script also needs Bash, Git, and GNU tar.
The build downloads Ubuntu packages and the Python dependencies in `requirements.txt`.
The test runs as an unprivileged user with no network access. It checks MCP stdio,
Pandoc format discovery, inline and local file conversion, and the repository context.

From the repository root, run:

```bash
docker build --tag pandoc-mcp:local .
bash scripts/test_docker.sh
```

The test script takes the current contents of files listed in Git. Add new project files to
Git before running the script so it includes them. It works from a linked Git worktree.
The image starts the stdio server by default. For an MCP client that starts the image, use
`docker run --rm -i pandoc-mcp:local`.

The [ralphify migration plan](./plans/archive/ralphify/plan.md) is archived.
See the [plans index](./plans/AGENTS.md) for active plans.

---

## Acknowledgement

Some ideas here were taken from [Ponytail](https://github.com/DietrichGebert/ponytail) with great gratitude.

## License

MIT — see [LICENSE](LICENSE).

## Local storage

Use `list_roots()` to discover the permitted input and output directories.
Relative paths start at the user profile unless the host sets narrower roots.
Pass absolute local paths or set `input_root` and `output_root` for one call.
A selected directory must exist. It restricts absolute paths on that call too.
Use paths native to the server. Use forward slashes under WSL.

The defaults include local temporary directories, AppData and mounted removable
or USB storage. The server checks mounts again on the next call. It does not mount
devices. A directory under /media or a non-system drive letter alone grants no access.
Network shares, mapped drives, redirecting Windows reparse points, system files
and known credential locations are denied. Keep the workspace free of concurrent
writers. These checks do not isolate the process from other local programs.

- Set `include_hidden=true` for hidden items. Protected paths stay blocked.
- Set `allow_appdata_write=true` for AppData destinations outside temporary folders.
- Set `allow_hydration=true` only for exact online-only files. The limit is 256 MiB
  of declared file sizes per request. Scans do not hydrate placeholder files.
- To enable Windows paths in WSL, the host sets `MCP_WSL_WINDOWS_PYTHON` to an
  absolute WSL path to a trusted native Windows Python 3 executable. The server
  queries local drive types and Windows attributes through that interpreter.
  If the probe fails, Windows paths remain unavailable.

The versioned policy ships as `mcp_fs_policy.py` and `mcp_windows.py` with a shared
conformance suite. Keep these files identical across the six repositories.

## Archive format handoff

Call `list_pandoc_formats(archive_only=true)` for a JSON map of filename
extensions to installed readers and writers to output extensions. This view
omits slide frameworks. TXT uses Markdown syntax. HTM and XHTML use HTML.
Use an explicit `source_format` to override a filename hint. The default
discovery call still lists all installed formats. A reader such as XLSX
does not imply a writer. Check legacy Office files before conversion.

The map uses `metadata` for the metadata server. Use the name your client
registered, such as `file_metadata`. Check both servers' `list_roots`.
Choose an output folder that the metadata server can read.

Write to a separate `output_file`. Check the result text from
`pandoc_convert` even if the MCP call succeeded.

- For a single file, use the path after `Written to`.
- For a batch, `output_file` is a directory. Resolve each successful output
  name under that directory and its selected output root. Record each
  `Error:` result. A file from an earlier run can still exist there.

Pass each successful file's exact path to `metadata.inspect_file`.
For HTML or Markdown, compare the fields from
`metadata.read_document_attributes` with the source values.
