# Task factory pipeline

`factory.py` generates feature tasks for pallets/click. A model drafts; code decides.

## Stages

1. **Base check**: every test must pass in Docker on the unchanged base commit.
2. **Plan**: one call drafts a specification for one source area. In one run, each accepted
   task uses a different area. A word-overlap screen rejects close duplicates.
3. **Tests**: a separate call sees the instruction and the original source,
   never the solution. A static screen rejects tests that read docstrings,
   annotations, source code or private names.
4. **Solution**: another call returns edit blocks, limited to `src/click/`.
5. **Validation**: inside Docker, each side runs twice. All feature tests must
   pass with the solution, every previously passing test must still pass, and
   every requirement needs a test. For new behaviour it must fail before and pass
   after. The planner marks requirements about unchanged behaviour (at least 3
   must be new); their tests may pass both before and after.
6. **Mutation testing**: small faults are put into new lines that run (not
   docstrings, annotations, signatures or imports). The tests must detect at least
   60% of a sample of up to 12, spread across the solution.
7. **Package and Harbor**: `nop` must score 0.0 and `oracle` 1.0, three trials
   each, with no broken regression tests.

A rejected attempt goes back to the call responsible, with the reason, up to the
attempt limit. If feature tests fail with the solution, the solution is retried
first, then the tests. Neither writer is shown the other's code. Mutation feedback
is only a count of missed faults.

The solution retry is told only which requirement numbers failed. It sees no test
names or errors, so it cannot copy behaviour that only a test asks for. If the new
solution also fails, the tests are rewritten, and the test writer sees which of its
tests failed with pytest's error summary lines (these can reveal some solution
output). An earlier version sent those lines to the solution writer; in one run it
added an undocumented attribute to satisfy a test, and review rejected the task.

## Run

```bash
python3 pipeline/factory.py check-model --model PROVIDER/MODEL
python3 pipeline/factory.py prepare
python3 pipeline/factory.py run --model PROVIDER/MODEL --count 1
```

Accepted tasks go to `generated/`. Prompts, replies, failures, metrics and a
report go to `runs/<time>/`.

## Self-test

`python3 pipeline/selftest.py /path/to/clean/click` checks the control flow with
a scripted model and local test runs. It uses no Docker, Harbor or real model.

## Limits

- Whether a feature already exists upstream is not checked automatically.
- A passing run does not show that the instruction and tests agree in every
  detail. Review each accepted task by hand.
- The duplicate screen compares words only.
- A task that would need a change to an existing test is rejected.
- Mutation operators are simple, line-based changes.
