# Pandoc requirements for suite-contracts-v1

## Goal and exclusions

Support opt-in discovery and one safe handoff. Keep native validation,
limits and side effects. No policy or storage expansion is in scope.
The source for R1 to R3 is the documented suite contract S1 to S5 and
its fixed examples below. Record target approval and date before execution
where the target requires it.

## Requirements

### R1. Qualified discovery

Use [the request and response](fixtures/discovery.json) and
[the portable helper](fixtures/suite_advertise.py). Return the reviewed
operations for `pandoc`. Check live input and output schemas and the
negotiated protocol. Preserve all old calls. Test invalid versions,
stale cursors, name swaps and schema changes in `tests/test_suite_discovery.py`.
Never return real roots, file names, private inputs or credentials.

### R2. Pandoc behavior

Use the native tests named in the second gate and `tests/test_suite_handoff.py`.
Check these cases against `server.py` and the fixed role map.

- Keep inline text distinct from a path. Pass a path-like literal with
  source_is_file=false and source_format=markdown. Check that no file
  opens. Require a format for inline input. Test an exact file and a
  glob with a directory output. Keep reference documents local.
- Compare a fragment with standalone HTML. Check the title in the head.
  Keep the formatting allowlist. Reject filters, remote resources and
  a source that is also its destination. Keep native repeated batch
  calls compatible. Use fresh output paths for workflow calls.
- Preserve each ordered batch line. A failed batch item stays an error.
  Replay the mixed response in `handoff.json`. Require partial status,
  one success, one error and no handoff. Never parse a path from text.
  Reject a directory, wildcard, inline result or failed item as a file.

### R3. Verified handoff

Use [the fixed consumer example](fixtures/handoff.json) in `tests/test_suite_handoff.py`.

Create `note.md` with a YAML title of `Sample` and a paragraph.
Run `pandoc.pandoc_convert` with `--standalone`. Inspect the exact
output file, then compare the `file_metadata.read_document_attributes`
call for `path=note.html`. Check that the HTML head has title `Sample`.
For the mixed case, force only the second conversion to fail. Assert
the native error marker and check that no second file exists.

## Constraints and delegated authority

Use only the step paths and gates. Keep the fixtures fixed. No original
may change. Require a new destination, separate state and both grants
for a workflow. Keep hidden paths, hydration and privilege flags out.
Escalate contradictions, a scope change or a protected check that cannot
run as written. Do not push or change another repository.

## Acceptance and evidence

Protect both step gates, all existing native assertions and the full
level in `test-levels.toml`. The first step lists the only permitted
changes to existing expectations. Record each gate and its result in
the step evidence. Follow [the test schedule](plan.md#test-schedule).

## Exceptions and retirements

None proposed. Record any incorrect test, documentation error or withdrawn
rule separately. A tolerated violation needs an owner decision, rationale,
affected parties, measurement and review date.
