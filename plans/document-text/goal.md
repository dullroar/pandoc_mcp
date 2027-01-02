# Compare the text of different editions

## Goal

Find the same ordered words in different files, even after a publisher
changes markup, punctuation or spacing. Show which comparison matched and
which evidence is missing. A reviewer decides whether the works are related.

## Ralph loop prompt

> Work on `document-text`. Read `AGENTS.md`, this goal, `plan.md` and `spec.md`.
> Start implementation after the owner approves the specification and checks.
> Use the assigned worktree and branch. Take only the assigned step.
> Change only its `touches` and its own status, evidence and resume notes.
> Run the gate unchanged. Fix in-scope failures. Record the command, result,
> revision and date before marking the step done. Commit the step.
> If interrupted, record what remains and set `in_progress`. If blocked, give
> the cause and set `blocked`. Use synthetic data. Keep logs outside Git.

## Done when

- The real stdio session finds equivalent prose across the supported readers,
  identifies weaker matches and declines incomplete comparisons.
- The document and mail readers have the same fixed answers for the shared
  samples. Either repository can run its tests offline.
- The combined checks in `spec.md` pass. Report coverage per reader.

## Out of scope

No archive scan, source edits, account actions, automatic deduplication,
repository renames or general natural language service.
