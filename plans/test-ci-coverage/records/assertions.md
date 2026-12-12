# Assertion ownership and duplicate review

Compared with baseline commit `58258fe6706439dacd1d6e92820fc0b96b662d2b`, no assertions or tests are removed or moved. R1 owns the inventory; R2 and the goal protect each listed behavior. The owner below remains `test_stdio.StdioTest.test_list_tools_and_convert`. Its consuming gates are Docker `python -m unittest discover -s tests -v`, `scripts/test_docker.sh`, hosted `check`, and the native discovery and focused diagnostic. `controls` owns its separate context and secret checks; no test is moved into or out of either job. The complete other test IDs and gate inventory are in [baseline](baseline.md).

| Existing assertion group | Invariant, fixture and boundary | Retained owner and evidence |
| --- | --- | --- |
| Initialize; list tools and format response | One real MCP stdio session; tool names, Pandoc version, input Markdown and output HTML5 discovery | Same test; stock Docker and native baseline passed |
| Inline conversion | Synthetic Markdown string, output content through stdio and real Pandoc | Same test, retained |
| Exact file | Synthetic file, response destination and generated HTML content | Same test, retained |
| One-match glob | Bulk response and output content, including one-match directory contract | Same test, retained |
| Two-match glob | Input changes between calls; ordered responses and second output content | Same test, retained |
| Empty glob | Missing pattern returns explicit error | Same test, retained |
| Literal bracket path | Existing literal file is read, not expanded as a character class | Same test, retained |
| Bracket glob with one match | Once a regular match exists, the same source is a glob; destination and content | Same test, retained |
| Bracket glob with two matches | Changed inputs produce two ordered results and second output content | Same test, retained |
| Broad glob with literal bracket match | Each glob result is escaped before pypandoc's own expansion; literal output content | Same test, retained; scratch negative below |

These cases use nine conversion calls and 12 real conversions. Similar-looking output checks have different inputs, mutation history or observable outputs; they are not equivalent duplicates. The full secret-guard and plan-preflight assertions remain in their respective tests and protect independent rules, inputs, modes and error paths. No shared mutable fixture or conversion result is introduced. Docker's Git-indexed snapshot and no-network run are unchanged.

## Scratch negative control

A synthetic direct API replay copied the current server source into memory, removed only `_glob.escape(f)` in the bulk conversion call, and created `part[12].md`, `part1.md`, and `part2.md`. The original returned the expected literal result and `<p>Literal.</p>` content. The mutation still returned the literal destination response but wrote combined `Part 1` and `Part 2` HTML to that destination; the retained broad-glob content assertion equivalent failed. This isolates the second-expansion protection and shows why the response assertion alone is insufficient. This was a direct API replay, not a rerun of the real stdio unittest. The protected stdio test remains intact; no tracked code was mutated.

The coordinating runner also executed the actual retained stdio test outside the sandbox against a disposable copy with the same single mutation. It exited 1: unittest reported an error group from the transport context, containing the intended content assertion failure comparing combined `Part 1` and `Part 2` HTML with `<p>Literal.</p>`. The raw negative log is retained outside the tree.
