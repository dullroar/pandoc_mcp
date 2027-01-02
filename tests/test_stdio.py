"""Exercise Pandoc through the MCP stdio entry point."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import CallToolResult, TextContent


SERVER = Path(__file__).resolve().parents[1] / "server.py"


class StdioTest(unittest.TestCase):
    def tool_text(self, result: CallToolResult) -> str:
        self.assertFalse(result.is_error, result.content)
        self.assertEqual(len(result.content), 1)
        content = result.content[0]
        self.assertIsInstance(content, TextContent)
        return content.text

    def test_list_tools_and_convert(self):
        anyio.run(self.check_stdio)

    async def check_stdio(self):
        with TemporaryDirectory(prefix="pandoc-mcp-stdio-") as directory:
            server = StdioServerParameters(
                command=sys.executable, args=[str(SERVER)], cwd=directory
            )
            with anyio.fail_after(30):
                async with stdio_client(server) as (reader, writer):
                    async with ClientSession(reader, writer) as session:
                        info = await session.initialize()
                        assert info.server_info.version, "Missing implementation version"
                        tools = await session.list_tools()
                        self.assertEqual(
                            {tool.name for tool in tools.tools},
                            {"list_pandoc_formats", "pandoc_convert", "list_roots", "capabilities"},
                        )

                        formats = self.tool_text(await session.call_tool("list_pandoc_formats"))
                        version, inputs, outputs = formats.split("\n\n")
                        self.assertRegex(version, r"^pandoc \d+")
                        self.assertTrue(inputs.startswith("Input formats:\n"), inputs)
                        self.assertTrue(outputs.startswith("Output formats:\n"), outputs)
                        self.assertIn("markdown", inputs.split("\n", 1)[1].split(", "))
                        self.assertIn("html5", outputs.split("\n", 1)[1].split(", "))

                        import json
                        routes = json.loads(self.tool_text(await session.call_tool(
                            "list_pandoc_formats", {"archive_only": True})))
                        self.assertEqual(routes["readers"]["htm"], "html")
                        self.assertNotIn("pdf", routes["writers"])
                        self.assertNotIn("xlsx", routes["writers"])
                        self.assertIn("xlsx", routes["readers"])
                        self.assertEqual(routes["writers"]["ipynb"], "ipynb")
                        for name, contents in (("saved.HTM", "<p>Example</p>"),
                                               ("note.txt", "Example"), ("table.csv", "col\nExample")):
                            source = Path(directory) / name
                            source.write_text(contents, encoding="utf-8")
                            result = await session.call_tool("pandoc_convert", {"source": str(source), "to": "plain"})
                            self.assertIn("Example", self.tool_text(result))

                        inline = await session.call_tool("pandoc_convert", {
                            "source": "# Example\n\n**Synthetic fixture**\n",
                            "source_format": "markdown",
                            "source_is_file": False,
                            "to": "html5",
                        })
                        self.assertEqual(
                            self.tool_text(inline).strip(),
                            '<h1 id="example">Example</h1>\n<p><strong>Synthetic fixture</strong></p>',
                        )

                        crlf = await session.call_tool("pandoc_convert", {
                            "source": "# Example\n\nSecond paragraph",
                            "source_format": "markdown", "source_is_file": False,
                            "to": "html5", "extra_args": ["--eol=crlf"],
                        })
                        self.assertIn("</h1>\r\n<p>", self.tool_text(crlf))

                        fixture = Path(directory) / "example.md"
                        fixture.write_text("A *local* fixture.\n", encoding="utf-8")
                        output = fixture.with_suffix(".html")
                        written = await session.call_tool("pandoc_convert", {
                            "source": str(fixture),
                            "to": "html5",
                            "output_file": str(output),
                        })
                        self.assertEqual(self.tool_text(written), f"Written to {output}")
                        self.assertEqual(
                            output.read_text(encoding="utf-8").strip(),
                            "<p>A <em>local</em> fixture.</p>",
                        )

                        destination = Path(directory) / "batch"
                        request = {
                            "source": str(Path(directory) / "*.md"),
                            "to": "html5",
                            "output_file": str(destination),
                        }
                        one = self.tool_text(await session.call_tool("pandoc_convert", request))
                        self.assertEqual(one, "[example.md] → Written to example.html")
                        self.assertEqual((destination / "example.html").read_text(encoding="utf-8"),
                                         output.read_text(encoding="utf-8"))

                        (Path(directory) / "second.md").write_text("Second fixture.\n", encoding="utf-8")
                        many = self.tool_text(await session.call_tool("pandoc_convert", request))
                        self.assertEqual(many.splitlines(), [
                            "[example.md] → Written to example.html",
                            "[second.md] → Written to second.html",
                        ])
                        self.assertEqual((destination / "second.html").read_text(encoding="utf-8").strip(),
                                         "<p>Second fixture.</p>")

                        empty = self.tool_text(await session.call_tool("pandoc_convert", {
                            **request, "source": str(Path(directory) / "missing-*.md"),
                        }))
                        self.assertEqual(empty, "Error: No files match the source glob.")

                        await self.check_bracketed_paths(session, Path(directory))
                        await self.check_mcp_12_collisions(session, Path(directory))
                        await self.check_storage(session, Path(directory))

    async def check_mcp_12_collisions(self, session, root):
        for folder in ("first", "second"):
            path = root / folder / "same.md"
            path.parent.mkdir()
            path.write_text(folder, encoding="utf-8")
        destination = root / "collision"
        result = await session.call_tool("pandoc_convert", {
            "source": str(root / "*" / "same.md"), "to": "html5",
            "output_file": str(destination),
        })
        self.assertEqual(self.tool_text(result),
                         "Error: Multiple inputs map to same.html. No files written.")
        self.assertFalse(destination.exists())

    async def check_bracketed_paths(self, session, directory):
        literal = directory / "part[12].md"
        literal.write_text("Literal.\n", encoding="utf-8")
        request = {"source": str(literal), "to": "html5"}
        result = await session.call_tool("pandoc_convert", request)
        self.assertEqual(self.tool_text(result).strip(), "<p>Literal.</p>")

        destination = directory / "parts"
        request["output_file"] = str(destination)
        for count in (1, 2):
            (directory / f"part{count}.md").write_text(f"Part {count}.\n", encoding="utf-8")
            result = await session.call_tool("pandoc_convert", request)
            self.assertEqual(self.tool_text(result).splitlines(), [
                f"[part{i}.md] → Written to part{i}.html" for i in range(1, count + 1)
            ])
            self.assertEqual((destination / f"part{count}.html").read_text(encoding="utf-8").strip(),
                             f"<p>Part {count}.</p>")

        # A broader glob also selects the literal file. Convert its own contents.
        request["source"] = str(directory / "part*.md")
        result = await session.call_tool("pandoc_convert", request)
        self.assertIn("[part[12].md] → Written to part[12].html", self.tool_text(result).splitlines())
        self.assertEqual((destination / "part[12].html").read_text(encoding="utf-8").strip(),
                         "<p>Literal.</p>")

    async def check_storage(self, session, root):
        roots = await session.call_tool("list_roots")
        self.assertFalse(roots.is_error)
        self.assertTrue(any(root.is_relative_to(base) for base in roots.structured_content["input_roots"]))
        self.assertTrue(any(root.is_relative_to(base) for base in roots.structured_content["output_roots"]))
        source, output = root / "input", root / "output"
        source.mkdir()
        output.mkdir()
        for name in ("visible.md", ".draft.md", ".env.md"):
            (source / name).write_text("Example.", encoding="utf-8")

        async def convert(**kwargs):
            args = {"input_root": str(source), "output_root": str(output), "source": "visible.md",
                    "to": "html5", **kwargs}
            return self.tool_text(await session.call_tool("pandoc_convert", args))

        self.assertEqual(await convert(source="**/*.md", output_file="batch"),
                         "[visible.md] → Written to visible.html")
        self.assertEqual(await convert(source=".draft.md", include_hidden=True), "<p>Example.</p>\n")
        for request in [
            {"source": ".draft.md"},
            {"source": ".env.md", "include_hidden": True},
            {"source": str(root / "example.md")},
            {"source": "../example.md"},
            {"output_file": str(root / "forbidden.html")},
            {"extra_args": ["--reference-doc=../template.docx"]},
            {"extra_args": ["--defaults=config.yaml"]},
            {"extra_args": ["--lua-filter=custom.lua"]},
            {"extra_args": ["--sandbox=false"]},
            {"to": "custom.lua"},
            {"to": "pdf", "output_file": "book.pdf"},
        ]:
            self.assertTrue((await convert(**request)).startswith("Error:"), request)
        self.assertFalse((root / "forbidden.html").exists())
        # Exercise an actual writer that depends on Pandoc's embedded data.
        self.assertEqual(await convert(to="docx", output_file="book.docx"),
                         f"Written to {output / 'book.docx'}")
        self.assertTrue((output / "book.docx").read_bytes().startswith(b"PK"))
        (source / "template.docx").write_bytes((output / "book.docx").read_bytes())
        self.assertEqual(await convert(to="docx", output_file="report.docx",
                                       extra_args=["--reference-doc=template.docx"]),
                         f"Written to {output / 'report.docx'}")
        # An indirect reStructuredText include must not read another document.
        (root / "private.rst").write_text("Private fixture", encoding="utf-8")
        result = await convert(source_is_file=False, source_format="rst",
                               source=f".. include:: {root / 'private.rst'}\n")
        self.assertNotIn("Private fixture", result)
