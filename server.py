"""Pandoc Document Conversion MCP Server

When this MCP server is available, agents should prefer pandoc_convert for
document format conversion instead of attempting large conversions in-model.
The model should use its own reasoning for selecting formats, flags, and
post-conversion cleanup, but should delegate the mechanical conversion step
to pandoc whenever possible.

BULK OPERATIONS (pass a glob, skip the loop)
=============================================

pandoc_convert accepts a glob pattern for source (when source_is_file=True) to
convert an entire folder of documents in one call. Supply a directory path
(trailing slash, e.g. "html/") as output_file — the tool expands the glob
internally and converts every match. This is almost always the right choice for
batch work: one tool call beats N sequential calls.

    pandoc_convert("docs/*.md", to="html5", output_file="html/", extra_args=["--standalone"])
    pandoc_convert("reports/*.rst", to="docx", output_file="word/")
    pandoc_convert("pages/*.html", to="gfm", output_file="markdown/", extra_args=["--wrap=none"])

The output format extension is inferred from the `to` parameter automatically.

WORKED EXAMPLES

HTML → GitHub-Flavored Markdown:
    pandoc_convert("report.html", to="gfm", extra_args=["--wrap=none"])

Convert all HTML files in a folder to Markdown (one call, no loop):
    pandoc_convert("site/*.html", to="gfm", output_file="markdown/", extra_args=["--wrap=none"])

Markdown → standalone HTML:
    pandoc_convert("notes.md", to="html5", extra_args=["--standalone", "--toc"])

Markdown → docx with reference template:
    pandoc_convert("draft.md", to="docx", output_file="draft.docx", extra_args=["--reference-doc=template.docx"])

Convert all Markdown files to Word docs (one call, no loop):
    pandoc_convert("drafts/*.md", to="docx", output_file="word/")

Convert raw Markdown text to HTML5:
    pandoc_convert("# Hello\\n\\nWorld", to="html5", source_is_file=False, source_format="markdown")

See README.md for full tool reference and configuration options.
"""

import fnmatch
import glob as _glob
import json
import os
import re
import unicodedata
from importlib.metadata import version as package_version
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Annotated, Literal

import mcp_fs_policy as fs
import pypandoc
from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.types import CallToolResult, TextContent
from pydantic import Field

import suite_advertise
from suite_descriptors import DESCRIPTORS

# Prefer the build with embedded data files. A distro binary can require
# reads outside the sandbox to create a DOCX, ODT, PPTX or EPUB.
_bundle = Path(pypandoc.__file__).parent / "files" / ("pandoc.exe" if os.name == "nt" else "pandoc")
os.environ.setdefault("PYPANDOC_PANDOC", str(_bundle))


class PandocServer(MCPServer):
    async def call_tool(self, name, arguments, context=None):
        # Check raw keys and values before the SDK drops or converts them.
        if name == "capabilities" and not suite_advertise.valid_request(arguments):
            result = suite_advertise.error("pandoc", "invalid_request")
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(result))],
                structured_content=result,
            )
        return await super().call_tool(name, arguments, context)


mcp = PandocServer("Pandoc Conversion Server", version=package_version("mcp"))


@mcp.tool()
async def capabilities(
    ctx: Context,
    contract_version: Literal[1],
    tool: Annotated[str, Field(pattern="^[a-z][a-z0-9_-]{0,63}$")] = None,
    limit: Annotated[int, Field(ge=1, le=100)] = 20,
    cursor: Annotated[str, Field(min_length=1, max_length=4096)] = None,
) -> dict[str, object]:
    """List reviewed Pandoc operations. This call does not probe tools or grant access."""
    query = {"contract_version": contract_version, "limit": limit}
    if tool is not None:
        query["tool"] = tool
    if cursor is not None:
        query["cursor"] = cursor
    schemas = {item.name: (item.input_schema, item.output_schema) for item in await mcp.list_tools()}
    return suite_advertise.page("pandoc", DESCRIPTORS, schemas, ctx.protocol_version, query)


# Maps pandoc output format names to typical file extensions
_FORMAT_EXT = {
    "gfm": "md", "commonmark": "md", "commonmark_x": "md",
    "markdown": "md", "markdown_strict": "md", "markdown_mmd": "md",
    "html": "html", "html5": "html", "html4": "html",
    "docx": "docx", "odt": "odt", "pptx": "pptx",
    "epub": "epub", "epub2": "epub", "epub3": "epub",
    "rst": "rst", "latex": "tex", "context": "tex",
    "mediawiki": "wiki", "dokuwiki": "wiki", "tikiwiki": "wiki",
    "plain": "txt", "asciidoc": "adoc", "asciidoctor": "adoc",
    "textile": "textile", "org": "org", "json": "json",
    "rtf": "rtf", "ipynb": "ipynb", "typst": "typ",
    "man": "1", "ms": "ms", "opml": "opml",
}


# Do not infer a Pandoc AST from arbitrary JSON or an XML dialect from .xml.
_ARCHIVE_READERS = {
    "md": "markdown", "markdown": "markdown", "mdown": "markdown", "mkd": "markdown",
    "txt": "markdown", "htm": "html", "html": "html", "xhtml": "html",
    "tex": "latex", "adoc": "asciidoc", "typ": "typst",
    **{name: name for name in ("docx", "odt", "epub", "pptx", "xlsx", "csv", "tsv",
                               "rtf", "ipynb", "rst", "org", "opml", "textile")},
}


def _roots(output=False):
    key = "PANDOC_MCP_OUTPUT_ROOT" if output else "PANDOC_MCP_INPUT_ROOT"
    return [Path(os.environ[key])] if os.environ.get(key) else None


@mcp.tool()
def list_roots() -> dict[str, object]:
    """List authorized local input and output folders, including mounted removable media."""
    return fs.list_roots(inputs=_roots(), outputs=_roots(True))


def _path(raw, *, output=False, discover=False):
    base, relative = fs.locate(str(raw), roots=_roots(output), output=output, discover=discover)
    return base / relative


def _glob_matches(source: str) -> list[Path] | None:
    """Validate each directory before listing it. Do not follow links during discovery."""
    if not _glob.has_magic(source):
        return None
    parts = Path(source).parts
    if ".." in parts:
        raise ValueError("Parent traversal is not allowed.")
    start = next(i for i, part in enumerate(parts) if _glob.has_magic(part))
    root = _path(Path(*parts[:start]))
    matches = set()
    pending = [(root, start)]
    seen = set()
    while pending:
        parent, i = pending.pop()
        if (parent, i) in seen or not parent.is_dir():
            continue
        seen.add((parent, i))
        recursive = parts[i] == "**"
        if recursive and i + 1 < len(parts):
            pending.append((parent, i + 1))
        for entry in parent.iterdir():
            if not fnmatch.fnmatch(entry.name, parts[i]):
                continue
            try:
                candidate = _path(entry, discover=True)
            except fs.Denied:
                continue
            if candidate.is_file() and i == len(parts) - 1:
                matches.add(candidate)
            elif candidate.is_dir() and not candidate.is_symlink():
                if recursive or i + 1 < len(parts):
                    pending.append((candidate, i if recursive else i + 1))
    # Keep the exact-file fallback for legal names such as "part[12].md".
    if not matches and not any(c in source for c in "*?") and _path(source).is_file():
        return None
    return sorted(matches)


def _arguments(extra_args):
    # Pass --sandbox explicitly. Old backends must reject it instead of silently
    # ignoring a library option. A filter or PDF engine runs outside this sandbox.
    args = ["--sandbox"]
    flags = {"--toc", "--table-of-contents", "--standalone", "-s", "--number-sections",
             "--strip-comments", "--preserve-tabs", "--ascii", "--no-highlight"}
    for arg in extra_args or []:
        if arg in flags or re.fullmatch(
            r"--(wrap=(auto|none|preserve)|markdown-headings=(atx|setext)|"
            r"columns=[1-9][0-9]{0,3}|toc-depth=[1-6]|eol=(lf|crlf|native))", arg
        ):
            args.append(arg)
        elif arg.startswith("--reference-doc="):
            reference = _path(arg.partition("=")[2])
            if not reference.is_file() or reference.suffix.lower() not in {".docx", ".odt", ".pptx"}:
                raise ValueError("Use a local DOCX, ODT or PPTX reference document.")
            args.append(f"--reference-doc={reference}")
        else:
            raise ValueError("Unsupported Pandoc option. Use a documented formatting option.")
    return args


def _format(value):
    # Only built-in formats with optional extension toggles. pypandoc also
    # validates built-in names but permits a Lua file as a custom writer.
    if not re.fullmatch(r"[a-zA-Z0-9_]+(?:[+-][a-zA-Z0-9_]+)*", value):
        raise ValueError("Use a built-in Pandoc format.")
    name = re.split("[+-]", value.lower())[0]
    if name in {"pdf", "chunkedhtml"}:
        raise ValueError("Use a single-file format that supports the Pandoc sandbox.")
    return name


def _convert(source, to, source_format, args, destination):
    if isinstance(source, Path):
        source = _path(source)
        if not source.is_file():
            raise ValueError("Expected a local input file.")
        suffix = source.suffix.lower().lstrip(".")
        source_format = source_format or _ARCHIVE_READERS.get(suffix)
        _format(source_format or suffix)
        converter = pypandoc.convert_file
        # pypandoc expands globs too. Pass this match as a literal path.
        data = _glob.escape(str(source))
    else:
        converter = pypandoc.convert_text
        data = source

    if destination is None:
        # Inline MCP text has a portable default. Leave file output native.
        if not any(arg.startswith("--eol=") for arg in args):
            args = [*args, "--eol=lf"]
        return converter(data, to, format=source_format, extra_args=args)
    if destination.suffix.lower() == ".pdf":
        raise ValueError("PDF engines run outside the Pandoc sandbox.")
    if source == destination:
        raise ValueError("Use a separate destination.")
    # Publish only the completed file. Never truncate an existing file via a hard link.
    with TemporaryDirectory(dir=destination.parent) as scratch:
        staged = Path(scratch) / ("converted" + destination.suffix)
        converter(data, to, format=source_format, outputfile=str(staged), extra_args=args)
        os.replace(staged, _path(destination, output=True))
    return f"Written to {destination}"


@mcp.tool()
@fs.scoped
def pandoc_convert(
    source: str,
    to: str,
    source_format: str | None = None,
    source_is_file: bool = True,
    output_file: str | None = None,
    extra_args: list[str] | None = None,
) -> str:
    """Convert a document or glob. Read DOCX, ODT, HTM, RTF, EPUB, IPYNB, PPTX,
    XLSX, CSV and TSV when listed. TXT uses Markdown. Pass the written path to
    metadata.inspect_file under its input root. Use list_pandoc_formats(archive_only=true)
    to discover actual readers, writers and aliases.

    Accepts a glob pattern for source (when source_is_file=True) to convert an
    entire folder of documents in one call. Supply a directory path (e.g. "out/")
    as output_file — the tool expands the glob internally and converts every match.
    The output file extension is inferred from the `to` format automatically.

    Parameters
    ----------
    source : str
        File path when source_is_file=True (may be a glob, e.g. "docs/*.md"),
        or raw document text/markup when source_is_file=False.
    to : str
        Output format. Common values: gfm (GitHub-Flavored Markdown), commonmark,
        markdown, html, html5, docx, odt, rst, latex, mediawiki, epub, plain,
        asciidoc, textile, org, json. Use list_pandoc_formats() to see all options.
    source_format : str, optional
        Input format. Auto-detected from file extension when source_is_file=True.
        Required when source_is_file=False.
    source_is_file : bool, default True
        True  → source is a file path; calls convert_file().
        False → source is raw content string; calls convert_text().
        Inline results default to LF. Set --eol=crlf or --eol=native to override.
    output_file : str, optional
        Write output to this path. For bulk (glob) operations, supply a directory
        path (e.g. "out/") and each converted file is placed there. If omitted for
        a single file, converted content is returned as a string.
    extra_args : list[str], optional
        Formatting options from the allowlist, e.g.:
          ["--wrap=none"]                   — disable line wrapping
          ["--markdown-headings=atx"]       — use # headings in Markdown output
          ["--toc"]                         — insert a table of contents
          ["--standalone"]                  — produce a complete document
          ["--reference-doc=template.docx"] — use a Word template

    Returns
    -------
    str
        Converted document content, or a confirmation string if output_file was given.

    Examples
    --------
    Convert an HTML file to GitHub-Flavored Markdown without line wrapping:
        source="report.html", to="gfm", extra_args=["--wrap=none"]

    Convert all HTML files in a folder to Markdown (one call, no loop):
        source="site/*.html", to="gfm", output_file="markdown/", extra_args=["--wrap=none"]

    Convert raw Markdown text to HTML5:
        source="# Hello\\n\\nWorld", to="html5", source_is_file=False, source_format="markdown"

    Convert a Markdown file to Word, writing to disk:
        source="draft.md", to="docx", output_file="draft.docx"

    Convert all Markdown files to Word (one call, no loop):
        source="drafts/*.md", to="docx", output_file="word/"
    """
    try:
        target = _format(to)
        if source_format:
            _format(source_format)
        if not source_is_file and not source_format:
            return "Error: source_format is required when source_is_file=False."
        args = _arguments(extra_args)
        destination = _path(output_file, output=True) if output_file else None
        files = _glob_matches(source) if source_is_file else None
        if files is None:
            return _convert(_path(source) if source_is_file else source, to, source_format, args, destination)
        if not files:
            return "Error: No files match the source glob."
        if destination is None:
            return "Error: output_file (directory path) is required for bulk pandoc_convert"

        names = set()
        outputs = []
        extension = _FORMAT_EXT.get(target, target)
        for path in files:
            name = f"{path.stem}.{extension}"
            key = unicodedata.normalize("NFC", name).casefold()
            if key in names:
                return f"Error: Multiple inputs map to {name}. No files written."
            names.add(key)
            outputs.append(_path(destination / name, output=True))
        if set(outputs).intersection(files):
            return "Error: Use a separate destination for batch conversion."
        destination.mkdir(parents=True, exist_ok=True)
        results = []
        for path, out in zip(files, outputs):
            try:
                _convert(path, to, source_format, args, out)
                results.append(f"[{path.name}] → Written to {out.name}")
            except Exception as exc:
                results.append(f"[{path.name}] → Error: {exc}")
        return "\n".join(results)
    except Exception as exc:
        return f"Error: {exc}"


@mcp.tool()
def list_pandoc_formats(archive_only: bool = False) -> str:
    """List installed built-in formats available for sandboxed conversion.

    Set archive_only=true for a JSON extension map with reader and writer directions.
    Call this to discover valid values for the `to` and `source_format` parameters
    of pandoc_convert(), or to check which formats this pandoc installation supports.
    """
    try:
        version = pypandoc.get_pandoc_version()
        inputs, outputs = pypandoc.get_pandoc_formats()
        if archive_only:
            return json.dumps({
                "version": str(version),
                "readers": {ext: reader for ext, reader in _ARCHIVE_READERS.items() if reader in inputs},
                "writers": {writer: ext for writer, ext in _FORMAT_EXT.items() if writer in outputs},
                "unavailable_readers": sorted(ext for ext, reader in _ARCHIVE_READERS.items()
                                              if reader not in inputs),
                "other_tools": {"pdf": "metadata.inspect_container", "sqlite": "metadata.query_sqlite",
                                "zip": "archive.inspect_archive"},
                "legacy_office": "Convert DOC, PPT, XLS, XLR and WPS to modern formats first.",
                "handoff": "Use output_file as metadata.inspect_file path under a permitted input root.",
            }, sort_keys=True)
        input_list = ", ".join(sorted(inputs))
        output_list = ", ".join(sorted(set(outputs) - {"pdf", "chunkedhtml"}))
        return (
            f"pandoc {version}\n\n"
            f"Input formats:\n{input_list}\n\n"
            f"Output formats:\n{output_list}"
        )
    except Exception as e:
        return f"Error: {e}"


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Pandoc MCP server")
    parser.add_argument(
        "--transport",
        default="stdio",
        choices=["stdio", "sse"],
        help="stdio (default) for Claude Desktop/Code; sse for HTTP/SSE clients",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Bind host for SSE transport (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Bind port for SSE transport (default: 8000)",
    )
    args = parser.parse_args()

    if args.transport == "sse":
        mcp.run(transport="sse", host=args.host, port=args.port)
    else:
        mcp.run()
