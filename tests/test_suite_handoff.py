"""Exercise the Pandoc handoff with private files and a fixed consumer double."""

import hashlib
import os
import unittest
from dataclasses import dataclass, replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import server


# Keep the reviewed example available without the plan or a peer installation.
HANDOFF = {
    "producer": {
        "id": "make", "server": "pandoc", "tool": "pandoc_convert",
        "request": {
            "contract_version": 1,
            "options": {"to": "html5", "extra_args": ["--standalone"]},
            "inputs": {"source": {"path": "note.md"}},
            "outputs": {"destination": {"path": "note.html"}},
        },
    },
    "arguments": {
        "to": "html5", "extra_args": ["--standalone"], "source_is_file": True,
        "source": "note.md", "output_file": "note.html",
    },
    "verified_file": "note.html",
    "consumer": {
        "id": "check", "server": "file_metadata", "tool": "read_document_attributes",
        "request": {
            "contract_version": 1,
            "options": {"fields": ["title"]},
            "inputs": {"source": {"$file": "make", "path": "note.html"}},
        },
    },
    "consumer_arguments": {"fields": ["title"], "path": "note.html"},
    "consumer_schema_digest": "62938f00993d33609fbd8cf6483deeb8fd7b5f79c26a63ae65495f1ab580e15d",
    "batch": {
        "native": "[a.md] → Written to a.html\n[b.md] → Error: denied",
        "status": "partial",
        "items": [
            {"id": "0", "status": "ok", "details": {}, "warnings": [], "errors": []},
            {"id": "1", "status": "error", "details": {}, "warnings": [],
             "errors": ["conversion_failed"]},
        ],
        "artifacts": [],
    },
}


@dataclass(frozen=True)
class Receipt:
    producer: str
    path: str
    size: int
    digest: str


def inspect_output(producer, root, name):
    path = root / name
    if path.is_symlink() or not path.is_file():
        return None
    data = path.read_bytes()
    return Receipt(producer, name, len(data), hashlib.sha256(data).hexdigest())


def batch_result(native):
    # Only classify the status. Never use a reported name as a file reference.
    items = []
    for index, line in enumerate(native.splitlines()):
        ok = line.partition("] → ")[2].startswith("Written to ")
        items.append({
            "id": str(index), "status": "ok" if ok else "error",
            "details": {}, "warnings": [], "errors": [] if ok else ["conversion_failed"],
        })
    successes = sum(item["status"] == "ok" for item in items)
    status = "error" if not successes else "ok" if successes == len(items) else "partial"
    return {"status": status, "items": items, "artifacts": []}


class SuiteHandoff(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.source = root / "source"
        self.output = root / "output"
        self.source.mkdir()
        self.output.mkdir()
        self.enterContext(patch.dict(os.environ, PANDOC_MCP_INPUT_ROOT=str(self.source),
                                     PANDOC_MCP_OUTPUT_ROOT=str(self.output)))
        self.note = self.source / "note.md"
        self.original = b"---\ntitle: Sample\n---\n\nA paragraph.\n"
        self.note.write_bytes(self.original)
        self.html = self.output / HANDOFF["verified_file"]
        self.roots = [self.output]
        self.writer = ("pandoc", "pandoc_convert", self.html)
        self.reader = ("file_metadata", "read_document_attributes", self.html)
        self.grants = {self.writer, self.reader}
        self.consume = Mock()

    def tearDown(self):
        self.assertTrue(self.note.read_bytes() == self.original)

    def authorized(self):
        return self.roots == [self.output] and all(
            (step["server"], step["tool"], self.html) in self.grants
            for step in (HANDOFF["producer"], HANDOFF["consumer"])
        )

    def produce(self):
        step = HANDOFF["producer"]
        request = step["request"]
        self.assertEqual((step["server"], step["tool"]), self.writer[:2])
        descriptor = server.DESCRIPTORS[step["tool"]]
        source, = descriptor["inputs"]
        destination, = descriptor["outputs"]
        arguments = {
            **request["options"],
            source["selector"]: True,
            source["field"]: request["inputs"][source["role"]]["path"],
            destination["field"]: request["outputs"][destination["role"]]["path"],
        }
        self.assertEqual(arguments, HANDOFF["arguments"])
        name = arguments["output_file"]
        self.assertEqual(name, HANDOFF["verified_file"])
        if not self.authorized() or os.path.lexists(self.html):
            return None
        native = server.pandoc_convert(**arguments)
        if native != f"Written to {self.html}":
            return None
        return inspect_output(step["id"], self.output, name)

    def handoff(self, receipt, *, result=None, reference=None):
        consumer = HANDOFF["consumer"]
        request = consumer["request"]
        if reference is None:
            reference = request["inputs"]["source"]
        if result is not None and (result["status"] != "ok" or
                                   any(item["status"] != "ok" for item in result["items"])):
            return
        if not self.authorized():
            return
        producer = HANDOFF["producer"]["id"]
        name = reference["path"]
        if (not isinstance(receipt, Receipt) or reference["$file"] != producer
                or name != HANDOFF["verified_file"]
                or receipt != inspect_output(producer, self.roots[0], name)):
            return
        arguments = {**request["options"], "path": name}
        self.consume(consumer["server"], consumer["tool"], arguments)

    def test_standalone_handoff(self):
        fragment = server.pandoc_convert(source="note.md", to="html5", extra_args=["--wrap=none"])
        self.assertTrue(fragment.strip() == "<p>A paragraph.</p>")
        receipt = self.produce()
        self.assertIsNotNone(receipt)
        self.assertTrue((receipt.producer, receipt.path) == ("make", "note.html"))
        self.assertEqual(receipt.size, self.html.stat().st_size)
        with self.html.open("rb") as stream:
            self.assertTrue(receipt.digest == hashlib.file_digest(stream, "sha256").hexdigest())
        html = self.html.read_text(encoding="utf-8")
        head, closing, body = html.partition("<head>")[2].partition("</head>")
        self.assertTrue(closing and "<title>Sample</title>" in head)
        self.assertTrue(fragment.strip() in body)
        self.handoff(receipt)
        self.consume.assert_called_once_with(
            "file_metadata", "read_document_attributes", HANDOFF["consumer_arguments"]
        )

    def test_inline_literal_never_opens_source(self):
        arguments = {"source": "note.md", "source_is_file": False, "to": "html5"}
        with patch.object(server, "_path") as locate, patch.object(server.pypandoc, "convert_file") as read:
            missing = server.pandoc_convert(**arguments)
            self.assertTrue(missing == "Error: source_format is required when source_is_file=False.")
            inline = server.pandoc_convert(**arguments, source_format="markdown")
            self.assertTrue(inline.strip() == "<p>note.md</p>")
            locate.assert_not_called()
            read.assert_not_called()
        self.assertFalse(self.html.exists())
        self.handoff(inline)
        self.consume.assert_not_called()

    def test_denied_native_requests(self):
        for change in (
            {"source": "https://example.invalid/note.md"},
            {"extra_args": ["--filter=custom"]},
            {"extra_args": ["--reference-doc=https://example.invalid/template.docx"]},
        ):
            with patch.object(server.pypandoc, "convert_file") as convert:
                native = server.pandoc_convert(**{**HANDOFF["arguments"], **change})
                self.assertTrue(native.startswith("Error:"))
                convert.assert_not_called()
            self.assertFalse(self.html.exists())
            self.assertTrue(self.note.read_bytes() == self.original)
        # Both roots must admit the file to exercise the same-file guard.
        with patch.dict(os.environ, PANDOC_MCP_OUTPUT_ROOT=str(self.source)):
            native = server.pandoc_convert(source="note.md", to="html5", output_file="note.md")
            self.assertTrue(native == "Error: Use a separate destination.")
        self.consume.assert_not_called()

    def test_mixed_batch(self):
        for name in ("a.md", "b.md"):
            (self.source / name).write_bytes(name.encode())
        batch = self.output / "batch"
        convert = server.pypandoc.convert_file

        def fail_second(path, *args, **kwargs):
            if Path(path).name == "b.md":
                raise RuntimeError("denied")
            return convert(path, *args, **kwargs)

        with patch.object(server.pypandoc, "convert_file", side_effect=fail_second) as calls:
            native = server.pandoc_convert(source="[ab].md", to="html5", output_file="batch")
            self.assertEqual(calls.call_count, 2)
        fixture = HANDOFF["batch"]
        self.assertTrue(native == fixture["native"])
        self.assertTrue((batch / "a.html").read_text(encoding="utf-8").strip() == "<p>a.md</p>")
        self.assertFalse((batch / "b.html").exists())
        for name in ("a.md", "b.md"):
            self.assertTrue((self.source / name).read_bytes() == name.encode())
        expected = {k: fixture[k] for k in ("status", "items", "artifacts")}
        for response in (fixture["native"], native):
            result = batch_result(response)
            self.assertEqual(result, expected)
            self.handoff(None, result=result)
            self.consume.assert_not_called()

    def test_reject_partial_or_failed_item_even_with_receipt(self):
        receipt = self.produce()
        self.assertIsNotNone(receipt)
        mixed = batch_result(HANDOFF["batch"]["native"])
        self.handoff(receipt, result={**mixed, "items": mixed["items"][:1]})
        self.handoff(receipt, result={**mixed, "status": "ok"})
        self.consume.assert_not_called()

    def test_reject_wrong_reference_or_receipt(self):
        receipt = self.produce()
        self.assertIsNotNone(receipt)
        (self.output / "copy.html").write_bytes(self.html.read_bytes())
        for invalid in (None, replace(receipt, producer="other"), replace(receipt, path="copy.html"),
                        replace(receipt, size=receipt.size + 1), replace(receipt, digest="0" * 64)):
            self.handoff(invalid)
            self.consume.assert_not_called()
        for path in ("copy.html", "*.html", "."):
            self.handoff(receipt, reference={"$file": "make", "path": path})
        self.handoff(receipt, reference={"$file": "other", "path": "note.html"})
        self.consume.assert_not_called()

    def test_recheck_final_file(self):
        receipt = self.produce()
        self.assertIsNotNone(receipt)
        self.html.write_bytes(b"x" * receipt.size)
        self.handoff(receipt)
        self.html.unlink()
        self.handoff(receipt)
        self.html.mkdir()
        self.handoff(receipt)
        self.consume.assert_not_called()

    def test_require_one_root_and_both_grants(self):
        for grant in (self.writer, self.reader):
            self.grants.remove(grant)
            self.assertIsNone(self.produce())
            self.assertFalse(self.html.exists())
            self.grants.add(grant)
        receipt = self.produce()
        self.assertIsNotNone(receipt)
        for grant in (self.writer, self.reader):
            self.grants.remove(grant)
            self.handoff(receipt)
            self.grants.add(grant)
        for roots in ([], [self.source], [self.source, self.output]):
            self.roots = roots
            self.handoff(receipt)
        self.consume.assert_not_called()

    def test_require_fresh_destination_and_confirmed_write(self):
        with patch.object(server, "pandoc_convert", return_value=f"Written to {self.html}"):
            self.assertIsNone(self.produce())

        convert = server.pandoc_convert

        def unconfirmed(**arguments):
            convert(**arguments)
            return "Error: denied"

        with patch.object(server, "pandoc_convert", side_effect=unconfirmed):
            self.assertIsNone(self.produce())
        self.assertTrue(self.html.is_file())
        prior = self.html.read_bytes()
        with patch.object(server, "pandoc_convert") as retry:
            self.assertIsNone(self.produce())
            retry.assert_not_called()
        self.assertTrue(self.html.read_bytes() == prior)
        self.consume.assert_not_called()
