# Innodata AI Hackathon, Track 1: Coding Task Factory

Work in progress. The goal is a pipeline that generates Harbor 0.25.x
feature tasks from [pallets/click](https://github.com/pallets/click) at commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`.

## Current status

| Task | Harbor nop / oracle |
|---|---|
| get-usage-in-info-dict | 0.0 (3 runs) / 1.0 (3 runs) |
| force-color-no-color-support | not run |
| set-frozenset-parameter-types | not run |
| ellipsis-multiple-metavars | not run |
| epilog-without-indentation | not run |

Only the first task has passed these checks. The other four are unfinished
drafts. See [AUDIT_REPORT.md](AUDIT_REPORT.md).

**The automated pipeline is not built yet.** `pipeline/generate_tasks.py` only
creates scaffolding from hardcoded task text. It calls no model and creates no
solutions or feature tests. Do not run it on `tasks/`: it can overwrite files.

## Validate the passing task

Requires Docker, Git, Harbor 0.25.x and network access to build the image.
Run from the repository root:

```bash
harbor run -p tasks/get-usage-in-info-dict -a nop    -k 3 -o ../harbor-out --no-delete -y
harbor run -p tasks/get-usage-in-info-dict -a oracle -k 3 -o ../harbor-out --no-delete -y
```

`--no-delete` keeps the containers for inspection.

## How grading works

1. `tests/test.sh` restores Click's original tests from the base commit.
2. If present, it applies `tests/test_updates.patch`: reviewed changes to
   existing tests that the new behaviour requires.
3. `tests/grade.py` runs the tests named in the two JSON lists. The reward is
   0.0 if any pass-to-pass test does not pass. Otherwise it is the share of
   fail-to-pass tests that pass.

## Tools and models used

- OpenCode with [TO FILL: model name]: task drafts and edits.
- Claude (Anthropic): review; wrote `grade.py`, `test.sh`,
  `test_updates.patch`, the corrected Dockerfile, the repository and license
  fields in `task.toml`, and drafts of these two reports.
- [TO FILL: any other tools or models]
- Harbor 0.25.0, Docker, pytest 9.2.0, Git.
