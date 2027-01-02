"""Check the public Pandoc discovery contract over MCP stdio."""

import hashlib
import json
import sys
import unittest
from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import anyio
from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client

import server
import suite_advertise


# Keep the reviewed examples independent of the server and the plan directory.
EXPECTED = {
    "list_pandoc_formats": {
        "tool": "list_pandoc_formats",
        "action": "discover",
        "subject": "document.formats",
        "meaning": "format_support",
        "inputs": [],
        "outputs": [],
        "schema_digest": "c23c1456e27f6cd899a0772809177f2a290b76c93831b6a0508797286285f24c",
        "options": [{"field": "archive_only", "type": "boolean", "required": False}],
        "units": {},
        "continuation": None,
        "approval": "none",
        "availability": "unknown",
        "reason": "not_probed",
        "effect": "read",
        "private": False,
        "probe": None,
        "proofs": ["native_status"],
        "limits": {"request_bytes": 524288, "timeout_seconds": 600},
        "native_only": None,
        "details": {},
    },
    "list_roots": {
        "tool": "list_roots",
        "action": "discover",
        "subject": "document.roots",
        "meaning": "root_grants",
        "inputs": [],
        "outputs": [],
        "schema_digest": "3eee68a994f38e2617d40afe093c2e6c5b15debdc3676f14eebf518678964ac1",
        "options": [],
        "units": {},
        "continuation": None,
        "approval": "none",
        "availability": "unknown",
        "reason": "not_probed",
        "effect": "read",
        "private": True,
        "probe": None,
        "proofs": ["native_status"],
        "limits": {"request_bytes": 524288, "timeout_seconds": 600},
        "native_only": None,
        "details": {},
    },
    "pandoc_convert": {
        "tool": "pandoc_convert",
        "action": "convert",
        "subject": "document.format",
        "meaning": "inline_text_or_files",
        "inputs": [
            {
                "many": False,
                "glob": True,
                "min_count": 1,
                "max_resolved": 4096,
                "role": "source",
                "field": "source",
                "kind": "document",
                "selector": "source_is_file",
                "required": True,
            },
        ],
        "outputs": [
            {
                "many": False,
                "glob": False,
                "min_count": 1,
                "max_resolved": 1,
                "role": "destination",
                "field": "output_file",
                "kind": "file",
                "on_glob": "directory",
                "required": False,
            },
        ],
        "schema_digest": "04ba9a776c350c75ac852df89e5fda6241b800e0c53803e559b9dd31429feebf",
        "options": [
            {"field": "extra_args", "type": "array[string]|null", "required": False},
            {"field": "source_format", "type": "string|null", "required": False},
            {"field": "to", "type": "string", "required": True},
        ],
        "units": {},
        "continuation": None,
        "approval": "none",
        "availability": "unknown",
        "reason": "not_probed",
        "effect": "write",
        "private": False,
        "probe": "list_pandoc_formats",
        "proofs": ["native_status", "artifact_receipt_if_written"],
        "limits": {"request_bytes": 524288, "timeout_seconds": 3600},
        "native_only": None,
        "details": {"reference_option": "--reference-doc="},
    },
    "capabilities": {
        "tool": "capabilities",
        "action": "discover",
        "subject": "document.capabilities",
        "meaning": "support",
        "inputs": [],
        "outputs": [],
        "units": {},
        "approval": "none",
        "effect": "read",
        "private": False,
        "proofs": ["native_status"],
        "probe": None,
        "limits": {"request_bytes": 524288, "timeout_seconds": 600},
        "native_only": "Use discovery outside workflow steps.",
        "details": {},
        "availability": "unknown",
        "reason": "not_probed",
        "schema_digest": "09b8186e10fc823c9fb3527e72afa3b68c203194d8c6da8b9b30a71c07066392",
        "options": [
            {"field": "contract_version", "type": "integer", "required": True},
            {"field": "tool", "type": "string", "required": False},
            {"field": "limit", "type": "integer", "required": False},
            {"field": "cursor", "type": "string", "required": False},
        ],
        "continuation": {
            "field": "cursor",
            "type": "string",
            "next": "next_cursor",
            "terminal": None,
            "query": "same_selection",
        },
    },
}

DISCOVERY = {
    "protocol": "2025-11-25",
    "input_schema": {
        "type": "object",
        "properties": {
            "contract_version": {"type": "integer", "const": 1},
            "tool": {"type": "string", "pattern": "^[a-z][a-z0-9_-]{0,63}$", "default": None},
            "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20},
            "cursor": {"type": "string", "minLength": 1, "maxLength": 4096, "default": None},
        },
        "required": ["contract_version"],
    },
    "output_schema": {"type": "object", "additionalProperties": True},
    "request": {"contract_version": 1, "tool": "capabilities", "limit": 20},
    "response": {
        "contract_version": 1,
        "server": "pandoc",
        "status": "ok",
        "operations": [
            {
                "tool": "capabilities",
                "action": "discover",
                "subject": "document.capabilities",
                "meaning": "support",
                "inputs": [],
                "outputs": [],
                "units": {},
                "approval": "none",
                "effect": "read",
                "private": False,
                "proofs": ["native_status"],
                "probe": None,
                "limits": {"request_bytes": 524288, "timeout_seconds": 600},
                "native_only": "Use discovery outside workflow steps.",
                "details": {},
                "availability": "unknown",
                "reason": "not_probed",
                "schema_digest": "09b8186e10fc823c9fb3527e72afa3b68c203194d8c6da8b9b30a71c07066392",
                "options": [
                    {"field": "contract_version", "type": "integer", "required": True},
                    {"field": "tool", "type": "string", "required": False},
                    {"field": "limit", "type": "integer", "required": False},
                    {"field": "cursor", "type": "string", "required": False},
                ],
                "continuation": {
                    "field": "cursor",
                    "type": "string",
                    "next": "next_cursor",
                    "terminal": None,
                    "query": "same_selection",
                },
            },
        ],
        "next_cursor": None,
        "warnings": [],
    },
    "pagination": {
        "request": {"contract_version": 1, "limit": 1},
        "order": ["capabilities", "list_pandoc_formats", "list_roots", "pandoc_convert"],
        "terminal": None,
        "expired": {
            "contract_version": 1,
            "server": "pandoc",
            "status": "error",
            "operations": [],
            "next_cursor": None,
            "warnings": ["stale_cursor"],
        },
    },
}


@asynccontextmanager
async def stdio():
    with TemporaryDirectory(prefix="pandoc-discovery-") as directory, anyio.fail_after(30):
        params = StdioServerParameters(
            command=sys.executable, args=[str(Path(server.__file__).resolve())], cwd=directory,
            env={"PANDOC_MCP_INPUT_ROOT": directory, "PANDOC_MCP_OUTPUT_ROOT": directory},
        )
        async with stdio_client(params) as streams:
            async with ClientSession(*streams) as session:
                yield session


def digest(tool, protocol):
    data = json.dumps([tool.input_schema, tool.output_schema, protocol],
                      sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode()).hexdigest()


class DiscoveryTest(unittest.TestCase):
    async def discover(self, session, request):
        result = await session.call_tool("capabilities", request)
        self.assertFalse(result.is_error)
        self.assertEqual(len(result.content), 1)
        self.assertEqual(json.loads(result.content[0].text), result.structured_content)
        return result.structured_content

    def test_stdio_discovery(self):
        anyio.run(self.check_stdio)

    async def check_stdio(self):
        pages = DISCOVERY["pagination"]
        async with stdio() as session:
            info = await session.initialize()
            self.assertEqual(info.protocol_version, DISCOVERY["protocol"])
            tools = {t.name: t for t in (await session.list_tools()).tools}
            self.assertEqual(sorted(tools), pages["order"])
            self.assertEqual(tools["capabilities"].input_schema, DISCOVERY["input_schema"])
            self.assertEqual(tools["capabilities"].output_schema, DISCOVERY["output_schema"])
            self.assertEqual(await self.discover(session, DISCOVERY["request"]), DISCOVERY["response"])
            unknown = {"contract_version": 1, "tool": "unlisted_tool"}
            self.assertEqual(await self.discover(session, unknown),
                             {**DISCOVERY["response"], "operations": []})

            query = pages["request"]
            cursors = []
            for name in pages["order"]:
                row = EXPECTED[name]
                self.assertEqual(digest(tools[name], info.protocol_version), row["schema_digest"])
                page = await self.discover(session, query)
                cursor = page["next_cursor"]
                self.assertEqual(page, {**DISCOVERY["response"], "operations": [row],
                                        "next_cursor": cursor})
                if name != pages["order"][-1]:
                    self.assertIsInstance(cursor, str)
                    self.assertTrue(1 <= len(cursor) <= 4096)
                    self.assertNotIn(cursor, cursors)
                    cursors.append(cursor)
                    query = {**query, "cursor": cursor}
                else:
                    self.assertIs(cursor, pages["terminal"])

            resume = {**pages["request"], "cursor": cursors[0]}
            for change in ({"tool": "list_roots"}, {"limit": 2}, {"cursor": "/private/note.md"}):
                self.assertEqual(await self.discover(session, {**resume, **change}), pages["expired"])
            await self.check_invalid_requests(session)

        # Restart with the same protocol and selection. Only the process key changes.
        async with stdio() as session:
            await session.initialize()
            self.assertEqual(await self.discover(session, resume), pages["expired"])

    async def check_invalid_requests(self, session):
        invalid = {**DISCOVERY["pagination"]["expired"], "warnings": ["invalid_request"]}
        self.assertEqual(await self.discover(session, {}), invalid)
        for field, values in {
            "contract_version": [True, False, 1.0, "1", 0, 2, None],
            "limit": [True, False, 1.0, "1", 0, 101, None],
            "tool": [None, 1, "", "a" * 65, "/private/note.md", "list_roots\n"],
            "cursor": [None, True, "", "x" * 4097],
            "input_root": ["/private/note.md"],
            "/private/note.md": ["unknown"],
        }.items():
            for value in values:
                request = {"contract_version": 1, field: value}
                self.assertEqual(await self.discover(session, request), invalid, field)

    def test_negotiated_protocol(self):
        anyio.run(self.check_protocol)

    async def check_protocol(self):
        # Request a different supported protocol so a fixed digest cannot pass.
        async with stdio() as session:
            request = types.InitializeRequest(params=types.InitializeRequestParams(
                protocol_version="2025-06-18", capabilities=types.ClientCapabilities(),
                client_info=types.Implementation(name="discovery-test", version="1"),
            ))
            info = await session.send_request(request, types.InitializeResult)
            self.assertEqual(info.protocol_version, "2025-06-18")
            session.adopt(info)
            await session.send_notification(types.InitializedNotification())
            tools = (await session.list_tools()).tools
            rows = [dict(EXPECTED[t.name], schema_digest=digest(t, info.protocol_version))
                    for t in sorted(tools, key=lambda t: t.name)]
            self.assertEqual(await self.discover(session, {"contract_version": 1}),
                             {**DISCOVERY["response"], "operations": rows})

    def test_live_listing_and_schema_changes(self):
        tools = anyio.run(server.mcp.list_tools)
        original = next(t for t in tools if t.name == "pandoc_convert")
        for change, warning in [
            ({"name": "replacement"}, "listing_changed"),
            ({"input_schema": {"type": "object"}}, "contract_changed"),
            ({"output_schema": None}, "contract_changed"),
        ]:
            changed = [t.model_copy(update=change) if t is original else t for t in tools]
            with patch.object(server.mcp, "list_tools", return_value=changed):
                result = anyio.run(server.mcp.call_tool, "capabilities", {"contract_version": 1})
                self.assertEqual(result.structured_content,
                                 {**DISCOVERY["pagination"]["expired"], "warnings": [warning]})

    def test_cursor_expiry_without_native_probes(self):
        pages = DISCOVERY["pagination"]
        with (
            patch.object(suite_advertise, "time") as clock,
            patch.object(server.fs, "list_roots") as roots,
            patch.object(server.pypandoc, "get_pandoc_version") as version,
            patch.object(server.pypandoc, "get_pandoc_formats") as formats,
            patch("builtins.open") as files,
            patch("io.open") as paths,
        ):
            clock.monotonic.return_value = 100
            call = server.mcp.call_tool
            first = anyio.run(call, "capabilities", pages["request"]).structured_content
            query = {**pages["request"], "cursor": first["next_cursor"]}
            clock.monotonic.return_value = 399
            second = anyio.run(call, "capabilities", query).structured_content
            self.assertEqual(second["operations"][0]["tool"], pages["order"][1])
            clock.monotonic.return_value = 400
            expired = anyio.run(call, "capabilities", query).structured_content
            self.assertEqual(expired, pages["expired"])
            for probe in (roots, version, formats, files, paths):
                probe.assert_not_called()
