# Technical explanation

## Goal

Generate five different feature tasks for pallets/click with an automated
pipeline, and keep enough evidence to show how each was checked.

## Core assumptions

- Every Click test that runs passes at the base commit; the pipeline checks this
  before each run.
- Tasks run on Linux, without network access or credentials.
- A reference solution changes only files under `src/click/`.
- Test names start with `test_r1_`, `test_r2_` and so on, which links each test
  to a requirement.
- Unstable results can be exposed by repeating runs. Repeats cannot rule them out.
- A model reply is plain text. It is parsed and checked before use.

## Reused components

| Component | Use |
|---|---|
| Click (BSD-3-Clause) | The starting repository and its tests |
| Harbor 0.25.0 | Task format and `nop` / `oracle` checks |
| Docker, `python:3.12-slim` image | Isolated test environment |
| pytest 9.2.0 | Test runner |
| Git | Patches and clean checkouts |
| OpenCode 2.1.4 | Connection to the models |

The pipeline uses only the Python standard library. Its grading templates grew
from the grader written for an early draft task.

## Model choices

All five tasks were drafted by `opencode/deepseek-v4.1-flash-free`. It was a
free model, and a large attached request reached it complete (`check-model`).
It reached a free usage limit during one run and had occasional connection
errors. `openrouter/nvidia/nemotron-3-ultra-550b-a55b:free` passed
`check-model`, but in a real run it tried to use tools and then reached a daily
free limit, so it created no task. An NVIDIA-hosted GLM model did not work
during setup. This is not a controlled comparison of the models.

## Task variation strategy

- The pipeline is given source areas (`--areas`) and shows the model only that
  area's source. In one run, each accepted task comes from a different area.
- A word-overlap screen compares a new specification with the tasks already in
  `generated/`.
- Across runs, the final set was kept varied by choosing areas.

| Task | Area | Source changed | Kind of behaviour |
|---|---|---|---|
| duration-param-type | types | `types.py` | Parses and validates a new input type |
| preserve-help-line-breaks | help | `formatting.py`, `core.py` | Text layout and inherited settings |
| ranked-completion-result-policies | completion | `shell_completion.py` | Filters, removes duplicates, sorts and limits results |
| bad-parameter-value-suggestions | errors | `exceptions.py` | Matches close values and extends error messages |
| opt-in-output-chunk-recording | testing | `testing.py` | Records output order across two streams |

## Design

**A model drafts; code decides.** The model's output is treated as untrusted
text. It becomes a task only if it passes checks that run in code.

| Stage | What happens |
|---|---|
| 1. Base check | No test may fail on the unchanged base commit |
| 2. Plan | The model proposes one feature for one source area. A word-overlap screen rejects close duplicates |
| 3. Tests | A separate call gets the instruction and original source, never the solution. A static screen rejects tests that inspect docstrings, annotations, source code or private names |
| 4. Solution | A separate call returns search-and-replace edits, limited to `src/click/` |
| 5. Validation | In Docker without network, runs are repeated to catch unstable results. Feature tests must pass with the solution, previously passing tests must still pass, and each requirement needs a test. New behaviour needs a test that fails before the change |
| 6. Mutation testing | At least 60% of a sample of up to 12 faults must be detected |
| 7. Harbor | The packaged task must score 0.0 with `nop` and 1.0 with `oracle`, 3 trials each |
| 8. Review | Done by Claude (Anthropic) after the pipeline, outside its code |

A failed check sends the attempt back to the call responsible, up to an attempt
limit. Each model call runs through OpenCode in an empty temporary folder. A
reply is discarded if the model used a tool other than file reading.

### Keeping tests and solutions independent

The test writer never sees the solution. The solution writer never sees the
tests. When feature tests fail, the first retry tells the solution writer only
which requirement numbers failed. If the test writer must retry after such a
failure, it receives its failing test names and error summary lines, which can
reveal some solution output.

This was not true in the first version, which sent error lines to the solution
writer. In one run it then added an undocumented attribute that only a test
asked for. Review rejected the task and the pipeline was changed.

## Results

### Runs that completed and reported metrics

Nine runs, all with `opencode/deepseek-v4.1-flash-free`:

| Measure | Count |
|---|---|
| Task attempts | 34 |
| Accepted by the pipeline | 13 |
| Rejected by the pipeline | 20 |
| Attempts ending in an infrastructure error | 1 |
| Model calls (including 3 failed calls) | 66 |
| Time spent in model calls | about 3 hours |
| Accepted, then rejected in review | 8 |
| **Kept** | **5** |

Reasons for the 20 pipeline rejections:

| Reason | Count |
|---|---|
| Feature tests failed with the solution | 12 |
| Existing Click tests broke | 5 |
| Tests too weak in mutation testing | 1 |
| A requirement lacked a suitable test | 1 |
| The test file was rejected as faulty | 1 |

### Runs without metrics

| Run | What happened |
|---|---|
| `20261129-133220` | Stopped because the Harbor environment was not activated |
| `20261129-193521` | 11 attempts ended in errors after the free usage limit was reached |
| `20261129-195824` | Nemotron model: replies discarded for using tools, then the daily free limit was reached. No task |

These are not included in the counts above.

## Review findings

The pipeline accepted 13 tasks. Review rejected 8 of them, so **passing the
automated checks was not enough**.

| Rejected task | Main problem |
|---|---|
| atomic-write-backups | Tests depended on docstrings |
| open-file-create-parents | A test required an unstated attribute; one test could not detect its target behaviour; the solution mishandled a path containing `..` |
| atomic-open-file-backup | A backup of a private file could become readable by others; a temporary file could be left behind; a test required unstated behaviour |
| terminal-hyperlink-styling | Link codes remained when color was off; text width was counted wrongly |
| record-prompt-interactions | Instruction and tests disagreed on how many records one call makes; a test required recording through an internal hook |
| echo-width-and-hanging-indent | Colored text wrapped too early; indentation and repeated spaces were lost |
| atomic-file-writes-with-backups | A call that failed could overwrite an earlier good backup |
| osc8-hyperlink-styling | Link codes remained with color off; width was counted wrongly; wrapping split a link code |

The last three had mutation scores of 12 of 12. Mutation testing measures whether
tests notice changes to the code that exists. In these tasks it did not reveal
missing cases or a flawed design.

`osc8-hyperlink-styling` repeated the main faults of the earlier
`terminal-hyperlink-styling`, although it had 32 fail-to-pass tests. Rejected
tasks are moved out of `generated/`, so the duplicate screen no longer saw the
earlier one.

Details are in the `REVIEW.md` files and `rejected-after-review/` folders in
`runs/`.

### Review of the five kept tasks

For each task, a second reference solution was written and run against the
feature tests, to look for tests that demand one particular implementation.
**These were written after reading the tests, so they are not blind checks.**
For opt-in-output-chunk-recording the second solution used a similar method.

| Task | Known limitations |
|---|---|
| duration-param-type | Fairly easy. Extremely large values raise `OverflowError` instead of `BadParameter`. One requirement adds little difficulty |
| preserve-help-line-breaks | Overlaps with Click's existing `\b` marker. Tests missed 3 of 12 sampled faults, including raw-block indentation, preserved paragraphs and a default-width branch |
| ranked-completion-result-policies | Fairly simple. The one missed fault changed error text |
| bad-parameter-value-suggestions | Easy. Reuses Click's existing suggestion wording. `click.prompt` retry messages do not show the suggestions |
| opt-in-output-chunk-recording | Unflushed text writes can merge into one chunk. `sys.stdout.buffer.writelines` is not recorded; Click's combined output misses it too. One sampled fault was caught by neither the feature tests nor Click's tests |

## Manual work

**Team:** ran the commands for setup, pipeline runs and Git, using steps from
Claude; sent run results for review; and moved rejected tasks out of
`generated/` as the reviews recommended.

**Claude (Anthropic):**

- Wrote the pipeline and changed it after observed failures:
  - the solution writer no longer receives test names or errors;
  - requirements are marked as new or unchanged behaviour, so unchanged
    behaviour no longer needs a test that fails first;
  - the reply parser ignores an abandoned code block;
  - the test prompt forbids assuming names the instruction does not define.
- Reviewed accepted tasks and recommended rejecting eight.
- Suggested which areas to run.

No file in the five kept tasks was edited by hand. Each matches its pipeline
candidate in `runs/`.

## Early drafts

Before the pipeline existed, five tasks were drafted with hand-directed prompts.
They are in `archive/early-drafts/` and are **not submitted**. A later check
found shared or broken reference solutions and test lists naming tests that do
not exist, among other problems. For `get-usage-in-info-dict`, which had passed
Harbor, a public Click pull request
([#3809](https://github.com/pallets/click/pull/3809)) adds the same core line.
`force-color-no-color-support` was not validated in Harbor.

## Limitations of the pipeline

- It does not check automatically whether a feature already exists upstream.
  On 1 December 2026 the main new names of the kept tasks were searched in the
  code of all three branches of the Click repository, with no match; web
  searches were also made. **This does not prove that a feature is new.**
- Related ideas exist.
  [Issue #3016](https://github.com/pallets/click/issues/3016) asks for help text
  that keeps line breaks and still wraps, and a comment links a fork with a fix.
  [Pull request #1059](https://github.com/pallets/click/pull/1059) concerns
  sorting completions in an earlier completion system. A duration type is a
  common idea that other public projects also list.
- It cannot tell whether an instruction and its tests agree in every detail, or
  whether the reference solution behaves well outside the tests.
- The duplicate screen compares words only, and does not remember rejected tasks.
- Mutation operators are simple, line-based changes applied to a sample.
- It keeps retrying after a usage limit is reached.
- It relies on OpenCode's permission settings and discards replies that used
  tools; it does not switch tools off.
- A feature that needs a change to an existing test is rejected.
- The tasks are small, and several are easy.

## Next improvements

1. Add a review stage that compares each requirement with each test.
2. Require edge-case checks for failed calls, styled text and file safety.
3. Add an automated upstream search before a feature is accepted.
4. Stop a run when a usage limit is detected.
5. Measure difficulty by running solver agents on each task. This has not been done.
