# Audit record

base-commit: 48606a982a7f8713eb66593bd3096b61ba0fbd13
python-version: 3.12.3
suite-command: bash scripts/test_docker.sh
id-format: unittest-verbose
runs: 3
ci-command: context.yml: python3 scripts/check_context.py
ci-command: context.yml: python3 scripts/secret_guard.py --tracked
ci-command: context.yml: python3 scripts/secret_guard.py --range "$BASE_SHA..$HEAD_SHA"
ci-command: context.yml: python3 scripts/secret_guard.py --tracked
ci-command: context.yml: python3 scripts/secret_guard.py --range "$BASE_SHA..$HEAD_SHA"
ci-command: context.yml: python3 scripts/check_context.py
ci-command: context.yml: python3 scripts/plan_preflight.py --all
ci-command: context.yml: bash scripts/test_docker.sh
run-1-seconds: 16.3
run-1-exit: 0
run-1-ids: none
run-1-id-hash: none
run-2-seconds: 8.8
run-2-exit: 0
run-2-ids: none
run-2-id-hash: none
run-3-seconds: 8.9
run-3-exit: 0
run-3-ids: none
run-3-id-hash: none
report-split: yes
report-split-action: the Declare step writes the runner report to its own stream, with the same discovery and exit status
collect-refused: inventory does not match the suite summary: tests parsed 33, summary 34
collect-refused: inventory does not match the suite summary: tests parsed 33, summary 34
collect-refused: inventory does not match the suite summary: tests parsed 33, summary 34
median-seconds: 8.9
ids-equal: unknown
result: fail (ids not read)

## Notes

- Tests that hosted CI does not run: none. The `check` job runs `bash scripts/test_docker.sh`, which runs `python -m unittest discover -s tests -v` and `python scripts/check_context.py` in Docker.
- Commands that I could not run on the host: `docker` was refused by the agent allowlist when called directly. `bash scripts/test_docker.sh` ran through the audit tool. The Docker daemon worked.
- Host-side command without Docker: `python3 -m unittest discover -s tests -v` runs 34 tests in about 5.3 seconds. It does not pass on this host: `test_stdio.StdioTest.test_list_tools_and_convert` fails because the module `pypandoc` is not installed. The other 33 tests pass. A host-side level needs `pypandoc` and Pandoc installed, so no fast host-side command without extra setup exists yet.
- Report split: the audit parsed 33 test IDs and the suite summary says 34. `f02-declare` must fix the report and run the audit again.
- Source of the Docker run: the audit used `--ids unittest-verbose`.
