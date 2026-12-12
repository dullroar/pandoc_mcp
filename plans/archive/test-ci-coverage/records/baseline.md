# Baseline: Pandoc MCP test and CI coverage

Candidate: `58258fe6706439dacd1d6e92820fc0b96b662d2b`. Baseline inputs are the tracked tree at that commit, with synthetic test fixtures. Runtime logs remain outside the tree. Native measurements use the worktree as cwd and the existing primary virtual environment, without installation or modification. Host: Linux 6.6.87.2 WSL2 x86_64, Python 3.12.3, Pandoc 3.1.3, pypandoc 1.17 and MCP 1.27.2. Docker uses Ubuntu 24.04, a venv, Pandoc and `mcp<2`; requirements `mcp[cli]` and `pypandoc` are unpinned. The controls shim pins deterministic-controls at `3a2e9f3d95136958c54f73c831e84b971fc9a054`.

## Local baseline

The production-equivalent local entry point is `bash scripts/test_docker.sh`. It creates a Git-indexed current-content snapshot without Git metadata, builds an image, and runs `python -m unittest discover -s tests -v` and `python scripts/check_context.py` with no network. Three stock runs passed 34 tests, no skips, and context checks: 16.08 seconds first build, 8.64 and 9.09 seconds warm. The first run includes build/setup and is not a clean-cache cold install measurement.

A native sandbox diagnostic used the same unittest discovery and existing virtual environment. It ran 34 tests in 35.062 seconds but failed the stdio test at its AnyIO 30-second deadline (35.39 seconds wall). This is not a passing baseline. The separate outside-sandbox native runs below are the comparison for native execution.

## Test inventory

Discovery collects these 34 unittest IDs. No skips were reported by the stock Docker runs. Parameterized loops are part of their owning test, not separate IDs; they must remain covered.

- `test_plan_preflight.GraphTests.test_ancestor_of_only_one_member_cannot_witness_a_conflict`
- `test_plan_preflight.GraphTests.test_block_inline_and_quoted_values_parse_the_same`
- `test_plan_preflight.GraphTests.test_dependency_cycle_gets_a_diagnostic`
- `test_plan_preflight.GraphTests.test_done_or_unknown_dependencies_do_not_connect_live_steps`
- `test_plan_preflight.GraphTests.test_segment_overlap`
- `test_plan_preflight.GraphTests.test_transitively_ordered_pairs_are_ignored`
- `test_plan_preflight.PreflightCliTests.test_all_checks_only_active_folders_with_steps`
- `test_plan_preflight.PreflightCliTests.test_bad_input_exits_two`
- `test_plan_preflight.PreflightCliTests.test_clean_and_done_fixtures_pass`
- `test_plan_preflight.PreflightCliTests.test_lane_fails_with_gate_of_independent_step`
- `test_plan_preflight.PreflightCliTests.test_note_is_counted_but_visible_only_on_request`
- `test_plan_preflight.PreflightCliTests.test_overlap_fails_with_gate_of_one_member`
- `test_secret_guard.TestExceptions.test_allow_entry_needs_reason`
- `test_secret_guard.TestExceptions.test_fingerprint_allow`
- `test_secret_guard.TestExceptions.test_inline_allow_needs_reason`
- `test_secret_guard.TestFiles.test_binary_file`
- `test_secret_guard.TestFiles.test_forbidden_names`
- `test_secret_guard.TestFiles.test_large_file`
- `test_secret_guard.TestFiles.test_npmrc_with_token`
- `test_secret_guard.TestFiles.test_unreadable_file`
- `test_secret_guard.TestModes.test_bad_range_and_not_a_repo`
- `test_secret_guard.TestModes.test_history`
- `test_secret_guard.TestModes.test_new_ref`
- `test_secret_guard.TestModes.test_range_added_and_removed`
- `test_secret_guard.TestModes.test_range_forbidden_file_and_spaces`
- `test_secret_guard.TestModes.test_staged`
- `test_secret_guard.TestModes.test_tracked`
- `test_secret_guard.TestRedaction.test_secret_never_printed`
- `test_secret_guard.TestRules.test_each_rule`
- `test_secret_guard.TestRules.test_generic_formats`
- `test_secret_guard.TestRules.test_generic_needs_length_and_entropy`
- `test_secret_guard.TestRules.test_placeholders`
- `test_secret_guard.TestRules.test_private_key_kinds`
- `test_stdio.StdioTest.test_list_tools_and_convert`

Subtests: preflight clean and done fixtures (2); invalid argument forms (3), plus missing and unreadable front matter; overlap cases (16, both directions); ancestor/descendant (2). Secret guard exercises each named synthetic rule, five generic formats, twelve placeholders, and nineteen forbidden names in subtests. Other loops cover six private-key kinds, multiple entropy and clean-name examples. The source fixture lists are the authoritative exact parameter inventory. These checks own distinct rule, graph, CLI, file and Git mode behaviors; setup and subprocess execution are not evidence that assertions are interchangeable.

## Conversion and transport ownership

`test_stdio.StdioTest.test_list_tools_and_convert` starts one real MCP stdio server and session, initializes it, lists both tools, checks format discovery and uses nine conversion requests. The nine comprise inline text; exact file to an output file; one-match and two-match globs; empty glob; literal bracket file; one-match and two-match bracket globs; and broad glob including a literal bracket filename. The requests invoke 12 real conversions: 1, 1, 1, 2, 0, 1, 1, 2 and 3 respectively. Each case observes its response and relevant output content or destinations. The broad glob and bracket-specific cases protect pypandoc's second glob expansion and literal path escaping. Input mutations and independent output files are intentional; sharing mutable outputs or dropping conversions would change the contract. The format response checks Markdown input and HTML5 output; the native conversion cases here use Markdown to HTML5.

A separate direct synthetic replay of the same ordered request shapes profiled `server.py` and pypandoc, not MCP transport. One sample on this host measured initial fixture file creation 0.055 ms; explicit format discovery 48.975 ms; inline 45.741 ms; exact file 35.521 ms; one-file glob 35.698 ms; two-file glob 72.322 ms; empty glob 0.158 ms; literal bracket 35.597 ms; one-match bracket 36.200 ms; two-match bracket 71.126 ms; and broad three-file glob 107.318 ms. A subprocess wrapper counted 45 attempted starts: 12 conversion processes, 13 each for input and output format listing, and seven version probes. The first explicit discovery includes path and version probing; each of 12 conversions performed two format-list subprocesses. This is a diagnostic single replay, not a full-suite timing or a proof of savings.

`_glob_matches` checks glob magic, expands and sorts matches, and checks whether a bracketed source is an existing literal when appropriate. The paths and file contents change between requests, so cached glob metadata or shared converted output would risk stale results. Fixture creation is negligible in this sample relative to real conversion. The measured repeated format discovery belongs to pypandoc's production conversion path; changing it would be a product behavior/cache change, outside the baseline reuse scope. There is no demonstrated independent, read-only fixture reuse candidate with material measured cost. Preserve real subprocesses, session, glob escapes and output assertions. Further optimization requires measured evidence and a separate scope decision if it changes product caching.

## Hosted and repeat measurements

The native command was `python -m unittest discover -s tests -v` using the existing virtual environment with an isolated Git configuration. Three outside-sandbox runs passed all 34 tests in 6.09, 5.92 and 6.13 seconds wall. The focused command `python -m unittest discover -s tests -p test_stdio.py -v` passed its one test in 1.15, 1.20 and 1.16 seconds wall. Each run had a 65-second external deadline. The sandbox failure and outside-sandbox passes establish a context difference, not its cause.

Hosted push run `49005990505` at the exact baseline commit succeeded for `check` and `controls`. Authenticated ruleset 27270353 requires both checks with strict up-to-date branches. Hosted `check` elapsed 61 seconds: setup 1 second, checkout under 1, tracked secret scan 1, context 4, preflight under 1, and combined Docker 51 seconds. `controls` elapsed 11 seconds: setup under 1, checkout 1, context 7, tracked scan under 1. Times are rounded per-step API values and do not necessarily sum to job elapsed time. Queue time was not established. The pull-request-only range scans were skipped on this push; they remain in both jobs for pull requests. The workflow has no artifact, release or deployment stage. Read-only job JSON and logs are retained outside the tree.

The installed pypandoc 1.17 `_convert_input` calls `_validate_formats` by default, which calls `get_pandoc_formats` and performs validation including format and output checks. That function starts the input and output format-list commands on each call. The observed public conversion signatures expose no format-list injection. Disabling validation, patching private dependency state, adding a production adapter, or changing binary/format selection would change the scoped contract. No such change is proposed.
