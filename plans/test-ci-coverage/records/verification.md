# Verification

The frozen candidate is `d227a1b1545298b39b8c61ca5f08f48aeaf1da0a`; its baseline is `58258fe6706439dacd1d6e92820fc0b96b662d2b`. This record is added after that candidate, so subsequent commits must be checked separately. [Baseline](baseline.md), [assertions](assertions.md), [reuse](reuse.md) and [review](review.md) record the inventory, ownership, measurements and review.

## Coverage and regression evidence

No production code, tests, Docker script, workflows, controls, dependency pins or release wiring changed between these revisions. The retained test assertions therefore keep their original owners. The stdio test keeps one real MCP session and Pandoc boundary, format discovery, nine conversion requests and 12 conversions. The assertion map distinguishes inline, exact file, singleton and multiple wildcards, empty wildcard, literal bracket path, one and two bracket matches, and broad wildcard selecting a literal bracket path. Responses, destination and output content remain checked. Plan preflight and secret guard tests retain their distinct graph, CLI, rule and Git-mode cases.

The scratch mutation removed the bulk literal-path escape only. The actual retained stdio test against the mutated disposable source failed: its error group contained the output-content assertion comparing combined Part 1 and Part 2 output with the expected literal content. A direct synthetic replay also passed on the original and failed that content assertion on the mutation. These are regression checks, not a change to the test or a substitute for the full gate.

The fresh read-only Terra review compared base `58258fe6706439dacd1d6e92820fc0b96b662d2b` with fixed head `e6860aa4596dcfdecb2f6ce2ae35b879ea2a3ca6` and found no material issue. The reviewer did not run tests or use network or publication credentials. The operator accepted that one review round; see [review](review.md).

## Local paired gates

Detached clean checkouts of each revision ran the stock `bash scripts/test_docker.sh` in the same host configuration, after one warm-up per side. Three paired wall times in seconds were baseline → candidate: 8.86 → 8.46, 8.65 → 8.46, and 8.38 → 8.23. Baseline median 8.65, range 8.38–8.86; candidate median 8.46, range 8.23–8.46. Order was reversed in the second pair. Each gate passed 34 tests and context checks, with no skips; normalized test IDs and outcomes match across each pair. The ranges overlap, the sample is small, and code and tests did not change, so these observations do not establish a causal runtime improvement. First-run and host details are in the baseline record.

An instrumented outside-sandbox native discovery run on each revision reported 34 test methods, 80 subtests, no failures and no skips. All 114 method/subtest IDs match after replacing only the two checkout root prefixes. This comparison does not count individual assertions or measure coverage. Separately, `check_context.py`, `plan_preflight.py --all`, and `secret_guard.py --tracked` passed on both clean checkouts. The previously recorded sandbox stdio timeout remains a distinct environment limitation; no cause has been established.

## Workflow and hosted checks

The workflow remains unchanged: pull requests and pushes to `main` run `check` and `controls`; pull requests include range secret scans. Checkout action pins, permissions, conditions, Docker snapshot and no-network runtime remain unchanged. The workflow has no matrix, tag, dispatch, schedule, release, artifact or deployment stage. Branch rules require both checks and an up-to-date branch. Baseline hosted results and timing are recorded separately in [baseline](baseline.md). Local timing does not predict hosted timing.

PENDING hosted candidate evidence.

## Hosted implementation candidate

[PR #12](https://github.com/dullroar/pandoc_mcp/pull/12) had base `58258fe6706439dacd1d6e92820fc0b96b662d2b`, implementation head `d227a1b1545298b39b8c61ca5f08f48aeaf1da0a` and synthetic candidate `9729683b5aab6a259dd8b1bb14594202a7529fa4`. The candidate had the recorded base and head parents and its tree matched the head tree.

- `.github/workflows/context.yml` attempt 1 completed with `check` (success), `controls` (success). [Actions run](https://github.com/dullroar/pandoc_mcp/actions/runs/49035710298)

The archive update requires an independent exact-head run before merge. The PR keeps that final hosted result and merge record.

Both jobs checked out `9729683b5aab6a259dd8b1bb14594202a7529fa4`. The two PR-only range scans passed. A local scan of the same range also passed. The hosted Docker log includes the real Pandoc stdio test and all 34 successful tests.
