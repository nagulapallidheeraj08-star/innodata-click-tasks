# Validation report

Overall status: **NOT READY** (1 of 5 tasks has passed nop and oracle).

## get-usage-in-info-dict

Adds a `usage` key to `Command.to_info_dict()`. Lists: 15 fail-to-pass
(11 feature tests, 4 updated Click tests) and 2430 pass-to-pass tests.

### Harbor runs, 28 November 2026

Saved records are in `evidence/get-usage-in-info-dict/`.

| Folder | Agent | Result |
|---|---|---|
| harbor-runs | nop | 3 x 0.0; 0/15 target tests; 24 broken regressions |
| harbor-runs | oracle | 3 x 0.0; 15/15 target tests; 24 broken regressions |
| harbor-runs-v2 | oracle | 3 x 1.0; 15/15 target tests; 0 broken |
| harbor-runs-v2 | nop | 2 x 0.0 with 0 broken; 1 trial hit a Docker Hub connection reset during the build |
| harbor-runs-v3 | nop | 3 x 0.0; 0/15 target tests; 0 broken; 0 exceptions |

The final result uses the v2 oracle run and the v3 nop run.

### Failure and fix

The 24 broken regressions were reported as pager tests. The Dockerfile at that
point installed Git with `--no-install-recommends` and did not install `less`.
After `less` was added, oracle runs had no broken regressions.

### Manual fixes

- Reference solution reduced to the usage feature only.
- First proposed updates to existing tests had wrong expected values for
  subcommands. They were replaced with `test_updates.patch`.
- Grader changed so that updated Click tests count toward the score.
- `test.sh` changed to apply the test updates after restoring original tests.
- Dockerfile changed so it does not copy the task's tests into the image, and
  fetches only the base commit.
- Added repository and license to `task.toml`.

An earlier report of passing Harbor runs is not counted: a search found no
saved reward files for it.

### Known limitations

- The reference solution is one line, so the task is likely to be easy.
- Several feature tests have weak assertions.
- Mutation testing: not run.
- Test lists were built outside the final container. The final runs confirm
  they behave as expected in it.
- Novelty against upstream: not verified.

## Other four tasks

Harbor: not run. Not ready. Earlier local checks (direct pytest, not Harbor)
found these problems:

- ellipsis and epilog solutions share one patch with the earlier usage patch,
  which mixes three features.
- set-frozenset solution does not export the new names and breaks existing
  tests.
- force-color behaves differently inside and outside a command.
- Several pass-to-pass lists name tests that do not exist, and the JSON files
  are not in the format the new grader requires.

## Pipeline

Not built: model-based generation, automatic validation, repair and mutation
testing.
