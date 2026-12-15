#!/usr/bin/env python3
"""Run me when: you change test-levels.toml or the hosted workflow that it names.

Check that the full level of test-levels.toml matches the commands of the hosted workflow.
Use only the standard library. Do not import runner code.

Known differences between the workflow and the full level:
- A workflow command with a prefix in `ci_only` runs only in hosted CI. It is not in `commands`.
- The workflow runs some commands in more than one job. The full level lists each command one time.
"""
import re
import sys
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DECLARATION = ROOT / "test-levels.toml"
GLOB_CHARS = set("*?[")


def load_declaration(path=DECLARATION):
    with open(path, "rb") as handle:
        return tomllib.load(handle)


def workflow_commands(text):
    """Return the single-line `run:` commands of a workflow, in order, without repeats."""
    found = []
    for line in text.splitlines():
        match = re.match(r"^\s*(?:-\s+)?run:\s+(\S.*?)\s*$", line)
        if match and match.group(1) not in found:
            found.append(match.group(1))
    return found


def compare(workflow, level):
    """Return the differences between the workflow commands and a declared level."""
    commands = level["commands"]
    ci_only = level.get("ci_only", [])
    problems = []
    for command in workflow:
        if any(command.startswith(prefix) for prefix in ci_only):
            continue
        if command not in commands:
            problems.append(f"workflow command not in the full level: {command}")
    for command in commands:
        if command not in workflow:
            problems.append(f"full level command not in the workflow: {command}")
    for prefix in ci_only:
        if not any(command.startswith(prefix) for command in workflow):
            problems.append(f"ci_only prefix not in the workflow: {prefix}")
    return problems


def fixed_part(pattern):
    """Return the leading path of a glob that has no glob character."""
    parts = []
    for part in pattern.split("/"):
        if GLOB_CHARS & set(part):
            break
        parts.append(part)
    return "/".join(parts)


class LevelsParityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_declaration()
        cls.full = cls.data["levels"]["full"]
        cls.workflow = workflow_commands((ROOT / cls.full["ci_workflow"]).read_text(encoding="utf-8"))

    def test_keys_that_this_test_uses(self):
        self.assertEqual(self.data["schema_version"], 1)
        self.assertIs(self.full["exclusive"], True)
        self.assertIsInstance(self.full["commands"], list)
        self.assertTrue(self.full["commands"])
        self.assertIsInstance(self.full["ci_workflow"], str)
        for rule in self.data["escalate"]:
            self.assertTrue(rule["reason"])
            self.assertTrue(rule["paths"])

    def test_workflow_has_commands(self):
        self.assertTrue(self.workflow)

    def test_full_level_equals_workflow(self):
        self.assertEqual(compare(self.workflow, self.full), [])

    def test_changed_workflow_command_is_found(self):
        changed = [c.replace("--tracked", "--all") for c in self.workflow]
        problems = compare(changed, self.full)
        self.assertIn("workflow command not in the full level: python3 scripts/secret_guard.py --all", problems)
        self.assertIn("full level command not in the workflow: python3 scripts/secret_guard.py --tracked", problems)

    def test_new_workflow_command_is_found(self):
        problems = compare(self.workflow + ["python3 scripts/new_check.py"], self.full)
        self.assertEqual(problems, ["workflow command not in the full level: python3 scripts/new_check.py"])

    def test_removed_workflow_command_is_found(self):
        removed = self.full["commands"][-1]
        problems = compare([c for c in self.workflow if c != removed], self.full)
        self.assertEqual(problems, [f"full level command not in the workflow: {removed}"])

    def test_ci_only_command_is_not_a_difference(self):
        extra = self.full["ci_only"][0] + ' "$BASE..$HEAD"'
        self.assertEqual(compare(self.workflow + [extra], self.full), [])

    def test_escalate_paths_exist(self):
        for rule in self.data["escalate"]:
            for pattern in rule["paths"]:
                fixed = fixed_part(pattern)
                self.assertTrue(fixed, f"{pattern}: no fixed path")
                self.assertTrue((ROOT / fixed).exists(), f"{pattern}: {fixed} does not exist")


if __name__ == "__main__":
    unittest.main()
