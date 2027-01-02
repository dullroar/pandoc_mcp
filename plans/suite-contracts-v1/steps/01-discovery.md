---
id: 01-discovery
status: pending
depends_on: []
touches:
  - plans/AGENTS.md
  - server.py
  - suite_advertise.py
  - suite_descriptors.py
  - tests/test_suite_discovery.py
  - tests/test_stdio.py
lane: none
requirements: [R1]
gate: python3 scripts/build_indexes.py && python3 scripts/check_context.py && PYTHONPATH=tests python3 -m unittest -v test_suite_discovery test_stdio
test_level: full
claimed_by: ""
claimed_at: ""
evidence: "2027-01-01, 122853a222fac190338d8804c50fb2e6eb7768d6. Gate exit 0. Five tests ran. No skips. See Record."
---

# Serve Pandoc discovery without changing old calls

## Change

Run `python3 scripts/build_indexes.py` to include this plan in
`plans/AGENTS.md`. Read [R1](../spec.md#r1-qualified-discovery).
Copy `fixtures/suite_advertise.py` unchanged to `suite_advertise.py`.
Put the data from `fixtures/descriptors.json` in
`suite_descriptors.py` as a Python constant. Use no plan or host
imports. Copy the expected discovery data into `tests/test_suite_discovery.py`
as fixed test values.

Add only `capabilities` to the exact tool set in `tests/test_stdio.py`.
Keep all three native signatures. Preserve both forms of
`list_pandoc_formats`, including archive_only=true. Preserve all
conversion, line ending, collision and option checks. Do not change
the text return type of `pandoc_convert`.

Match the exact input and output schemas in `fixtures/discovery.json`.
Check raw keys and types before SDK coercion. Reject unknown keys,
booleans as numbers, a missing version on v1 and unsupported versions.
Return bounded errors without echoing arguments. Call `page` with
`pandoc`, the descriptors, live schema pairs from `tools/list`, the
session protocol and the validated request. Do not pass omitted fields
as null. Discovery must not read files or start native probes.

## Do not change

Keep the gate, fixtures, native assertions, filesystem policy, error
codes and redaction. Do not edit files outside the listed scope.

## Already done by earlier steps

None. The seed supplies the fixed examples.

## Done when

Test real stdio discovery. Replay the filtered fixture and compare every
operation across one-item pages through null. Recompute digests from
both schemas and the negotiated protocol. Test a same-count name swap
and changed schema at the same version. Reuse a returned cursor after a
filter or limit change, after 300 seconds and after restart. Require
`stale_cursor`. Check that malformed input and private paths never leak.
Run the old calls and compare their results. No new tool grants a route.

## Record

On 2027-01-01, I started at `d1bdadfa613c540c54eac949f3b1e79fc54f29b6`.
The gate tested the six changes in `122853a222fac190338d8804c50fb2e6eb7768d6`.
The next commit records this evidence only.

- `git status --short --branch`, `git log -5 --oneline` and
  `git rev-parse HEAD` showed a clean step branch at the plan seed.
- `python3 scripts/plan_preflight.py plans/suite-contracts-v1` returned
  0 errors and 0 notes. `python3 scripts/build_indexes.py` added the plan
  to the index. `git diff -- plans/AGENTS.md` showed only that entry.
- Source and fixture checks used `cat`, `ls`, `wc -l`, `rg` and
  `python3 -c`. Python found MCP 2.4.1 and pypandoc_binary 1.17.
  SDK inspection showed that middleware is a list, the context class
  is in `mcp.server.mcpserver` and a lambda needs an explicit tool name.
  The corrected checks matched all native digests, both discovery schemas,
  the descriptor data and the fixed test values.
  `cmp plans/suite-contracts-v1/fixtures/suite_advertise.py suite_advertise.py`
  returned 0.
- `PYTHONPATH=tests python3 -m unittest -v test_suite_discovery` returned 1
  in the sandbox. Both stdio tests timed out. The two local tests ran
  without errors. `timeout 5 python3 -c 'import anyio;print(anyio.run(anyio.to_thread.run_sync, str, 123))'`
  returned 124 in the sandbox and printed `123` outside it.
  The same focused test command outside the sandbox ran four tests with
  no errors or skips.
- After the final test edits, I ran the gate once outside the sandbox.
  `python3 scripts/build_indexes.py && python3 scripts/check_context.py && PYTHONPATH=tests python3 -m unittest -v test_suite_discovery test_stdio`
  returned 0. All context checks and five tests ran without errors or
  skips. The native test confirmed that Pandoc blocked the indirect include.
  The discovery tests used two negotiated protocols, a real restart and
  a controlled clock at 299 and 300 seconds.
- `git diff --check` returned 0.
  `git add -- plans/AGENTS.md server.py suite_advertise.py suite_descriptors.py tests/test_suite_discovery.py tests/test_stdio.py`
  staged the six files. `git diff --cached --check` returned 0.
  `git diff --cached --stat` and `git status --short` confirmed the scope.
  `git commit -m "Serve reviewed Pandoc capabilities with strict request validation and live schema checks"`
  created `122853a`. The staged secret check found no issues.
- For the evidence edit, `python3 scripts/check_context.py` and
  `git diff --check` returned 0. `git diff --stat` showed only this file.

The driver owns the full level, including Docker and test ID comparison.
It must verify that level before merge.

## Resume notes

(none)
