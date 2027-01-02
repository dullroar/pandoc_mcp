---
id: 02-handoff
status: done
depends_on: [01-discovery]
touches:
  - tests/test_suite_handoff.py
lane: none
requirements: [R2, R3]
gate: PYTHONPATH=tests python3 -m unittest -v test_suite_handoff test_stdio test_fs_policy.StoragePolicy.test_no_replace_without_hard_links
test_level: full
claimed_by: codex cli-default
claimed_at: "2027-01-02T04:00:23Z"
evidence: gate passed 2027-01-02 at tree cf24d7bd5dc5 (driver-verified)
---

# Check standalone documents and batch failures

## Change

Implement all [R2 and R3 cases](../spec.md#requirements) in
`tests/test_suite_handoff.py`.
Use the existing synthetic setup and native calls. Copy the fixed
`fixtures/handoff.json` values into the test. Compare the producer
arguments with the role mapping. Run the producer on a private source
and check its result and the actual derivative independently.

Use the fixed consumer as a test double. Bind the exact `$file` path
and producer ID to a receipt for the final size and digest. Compare
the qualified consumer and its native arguments with the fixture.
Require a single input root and both grants. Check rejection before
any consumer call for a stale digest, missing receipt, changed path,
wrong producer, failed item, partial result or denied grant. Never
derive a path from returned text. Keep the host logic out of production.

## Do not change

Keep the gate, fixtures, native assertions, filesystem policy, error
codes and redaction. Do not edit files outside the listed scope.

## Already done by earlier steps

01-discovery supplies the reviewed roster and the portable helper.

## Done when

The domain cases and exact handoff pass with no peer installed.
Check that failure leaves the source unchanged and sends no consumer
call. Keep raw results, paths and diagnostic text private. Retain only
counts and bounded codes in public evidence.

## Record

On 2027-01-02 UTC, I started at `ba7e99e9babb58b9ecb3b30b69bdf3e3d8461b8a`.
The gate tested the changes in `2e66d14f8525d3020331eacecb9a371b665540a5`.
The next commit records only this evidence.

- `git status --short --branch` and `git log -6 --oneline --decorate`
  showed a clean step branch after discovery. `git rev-parse HEAD`
  confirmed the base and then the test commit. `date -u +%F` gave the date.
- `cat`, `ls -a`, `ls tests`, `head`, `rg` and `sed` showed the plan,
  role map, native calls, policy and existing test coverage. No handoff
  test existed. `which python3` selected the project environment.
  `python3 -c` confirmed the native function, MCP 2.4.1 and
  pypandoc_binary 1.17. The format check listed Markdown and HTML5.
- `python3 scripts/plan_preflight.py plans/suite-contracts-v1` returned
  0 errors and 0 notes.
- `PYTHONPATH=tests python3 -m unittest -v test_suite_handoff` ran twice.
  Both runs returned 0 with nine tests and no skips. The second run
  checked the exact same-file error with both roots set to one folder.
  `PYTHONPATH=tests python3 -c` compared the complete test example with
  the JSON fixture and found no differences.
- `timeout 5 python3 -c 'import anyio;print(anyio.run(anyio.to_thread.run_sync, str, 123))'`
  returned 124 in the sandbox and 0 outside it.
- `git add -- tests/test_suite_handoff.py` staged the new test.
  `git diff --cached --check` returned 0. `git diff --cached --stat`
  and `git status --short` showed only the new test.
- I ran the gate once outside the sandbox.
  `PYTHONPATH=tests python3 -m unittest -v test_suite_handoff test_stdio test_fs_policy.StoragePolicy.test_no_replace_without_hard_links`
  returned 0 with 11 tests and no skips. The mixed batch had one
  success, one `conversion_failed` and zero consumer calls. The stdio
  test confirmed that Pandoc blocked the indirect include.
- `git commit -m "Test verified Pandoc file handoff and partial batch failures"`
  created `2e66d14`. The staged secret check found no issues.
- `git diff --check` returned 0 for the evidence. `git diff --stat`
  and `git status --short` showed only this step file.

The driver owns the full level and test ID comparison. The parent owns
live peer verification. This gate used the fixed consumer double.

## Resume notes

(none)
