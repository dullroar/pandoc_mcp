# Audit record

base-commit: 8e2b0f7f0ab0cfd4091bcebdd045a657188f227a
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
run-1-seconds: 17.6
run-1-exit: 0
run-1-ids: 34
run-1-id-hash: 1678e473c1ec7836
run-2-seconds: 8.6
run-2-exit: 0
run-2-ids: 34
run-2-id-hash: 1678e473c1ec7836
run-3-seconds: 8.6
run-3-exit: 0
run-3-ids: 34
run-3-id-hash: 1678e473c1ec7836
report-split: no
median-seconds: 8.6
ids-equal: yes
result: pass

## Notes

- Tests that hosted CI does not run: none. The `check` job runs `bash scripts/test_docker.sh`, which runs the unittest suite and `python scripts/check_context.py` in Docker.
- Commands that I could not run on the host: `docker` was refused by the agent allowlist when called directly. `bash scripts/test_docker.sh` ran through the audit tool. The Docker daemon worked.
- Host-side command without Docker: `python3 -m unittest discover -s tests -v` needs `pypandoc` and Pandoc on the host. `test_stdio` fails without them. No fast host-side command without extra setup exists.
- Report split: the first audit (base `48606a9`) parsed 33 IDs and the summary said 34. Step `f02-declare` changed `scripts/test_docker.sh` to write the unittest report to its own file and print it after the suite. This audit ran on that change and read 34 IDs in all three runs.
- Source of the Docker run: the audit used `--ids unittest-verbose`.
