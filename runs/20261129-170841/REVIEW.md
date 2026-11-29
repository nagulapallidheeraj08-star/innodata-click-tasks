# Review: custom-usage-error-hints (0 of 1 accepted)

Reviewed by Claude (AI assistant) from the saved prompts, replies and logs.

- Attempt 1 (test fault): tests used `click.NoArgsIsHelpError`. The class is in
  `click.exceptions` and is not exported from `click`; the instruction does not
  ask for an export.
- Attempt 2: the solution retry received only "R6" and added no export. The same
  tests failed again, so the tests were rewritten, as intended.
- Attempt 3 (pipeline design fault): all 16 tests passed with the solution, but
  R6 only says behaviour stays unchanged, so its tests also pass before the
  change. The coverage rule demanded a failing-first test, which no fair test for
  R6 can provide. This attempt never reached mutation testing or Harbor.
- Attempt 4 (pipeline parser fault, caused the recorded reason): the model left a
  code block unfinished and started again. The parser took the unfinished block.
  Checked during review: the complete block also failed 4 of 8 tests with the
  attempt-3 solution, so it would not have passed validation either.

## Pipeline changes

- The planner marks each requirement "new" or "unchanged" (at least 3 new).
  Unchanged requirements may be covered by tests that pass before and after.
- The test-reply parser drops an abandoned code block.
- Self-test cases cover both changes.
