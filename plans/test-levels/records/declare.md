---
gist: "Read me when: you check the proof that test-levels.toml is valid, that the full check passes and that the test IDs match the audit."
---

# Declare record

runner-commit: 866c80f162ca8697a345dbeb5933a33c8434e8ce
head: 5f48169fbe8d7dd332f4ed33e176f90273ba485e
validator: ok
full-level: passed
ids-equal-to-audit: yes
verdict: fresh
regression: none (no host-side command runs without Docker: the unittest suite needs pypandoc and Pandoc on the host)

## Notes

- Validator: `python3 -I <runner>/lib/levels.py validate test-levels.toml` printed `levels: ok test-levels.toml`.
- Full check: `python3 -I <runner>/lib/checkpoint.py check . test-levels <scratch>/rt/test-levels <head> --level full` ended with `CHECK PASSED`. Times: `check_context.py` 0.2 s, `secret_guard.py --tracked` 0.2 s, `plan_preflight.py --all` 0.1 s, `scripts/test_docker.sh` 16.8 s. Total 17.2 s.
- IDs: `suite_ids.py compare` of the audit list (34 IDs, base `8e2b0f7`) and the check list (42 IDs) exited 0. The 8 new IDs are the tests of `tests/test_levels_parity.py`. No ID is missing.
- Verdict: `python3 -I <runner>/lib/evidence.py status . test-levels <scratch>/rt/test-levels` printed `verdict fresh`.
- Report split: the first audit read 33 IDs against a summary of 34. `scripts/test_docker.sh` now writes the unittest report to its own file and prints it after the suite. Discovery, exit status and outer command are the same. The audit then read 34 IDs in three runs.
- Skipped: hosted CI on the exact head. It is not run here. Next check: the `context` workflow on the pull request.
- Skipped: the `secret_guard.py --range` command. It runs only in hosted CI and is in `ci_only`.
