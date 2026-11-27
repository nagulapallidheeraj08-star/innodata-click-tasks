# Innodata AI Hackathon Track 1 - Coding Task Factory

Automated pipeline to generate 5 Harbor 0.25.x format feature-development tasks for the Click library.

## Project Structure

```
innodata-hackathon-track1/
├── AUDIT_REPORT.md              # Complete validation audit
├── pipeline/
│   ├── generate_tasks.py        # Pipeline script to generate task scaffolding
│   └── apply_set_frozenset.py   # Helper to apply set/frozenset patch
└── tasks/
    ├── force-color-no-color-support/      # FORCE_COLOR/NO_COLOR env var support
    ├── set-frozenset-parameter-types/     # Native SET/FROZENSET parameter types
    ├── ellipsis-multiple-metavars/        # Auto-ellipsis for multiple=True
    ├── epilog-without-indentation/        # epilog_indent parameter
    └── get-usage-in-info-dict/            # usage field in to_info_dict()
```

## Tasks Overview

| Task | Feature | GitHub Issue | Files Modified |
|------|---------|--------------|----------------|
| force-color-no-color-support | FORCE_COLOR/NO_COLOR support | #3022 | `src/click/globals.py` |
| set-frozenset-parameter-types | Native SET/FROZENSET types | #3036 | `src/click/types.py`, `src/click/__init__.py` |
| ellipsis-multiple-metavars | Auto-ellipsis for multiple | #3652 | `src/click/core.py` |
| epilog-without-indentation | epilog_indent parameter | #2881 | `src/click/core.py` |
| get-usage-in-info-dict | usage field in info_dict | #2992 | `src/click/core.py` |

## Harbor Task Format

Each task follows Harbor 0.25.x format:
```
task/
├── instruction.md          # Requirements (only file agent sees)
├── task.toml               # Config with base_commit cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
├── environment/Dockerfile  # Builds Click at base commit
├── solution/
│   ├── patch.diff          # Reference implementation
│   └── solve.sh            # Applies patch
└── tests/
    ├── test.sh             # Runs feature + regression tests
    ├── test_feature_*.py   # Feature tests (fail without patch)
    ├── fail_to_pass.json   # Feature test list (SWE-bench style)
    └── pass_to_pass.json   # Regression test list
```

## Validation Status

| Task | Feature Tests (no patch) | Feature Tests (with patch) | Regressions (with patch) |
|------|-------------------------|---------------------------|-------------------------|
| force-color | 8/12 FAIL | 12/12 PASS | 445/445 PASS |
| set-frozenset | 0/25 FAIL | 25/25 PASS | 10/2434 FAIL* |
| ellipsis | 5/11 FAIL | 11/11 PASS | 0/724 FAIL |
| epilog | 7/8 FAIL | 8/8 PASS | 4/2434 FAIL* |
| get-usage | 11/11 FAIL | 11/11 PASS | 4/2434 FAIL* |

*Intentional behavior changes requiring test expectation updates.

## Running Tests

```bash
# Apply a task's patch
cd /path/to/click
git apply /path/to/task/solution/patch.diff

# Run feature tests
python -m pytest /path/to/task/tests/test_feature_*.py -v

# Run regression tests (example)
python -m pytest tests/test_utils/test_style.py tests/test_utils/test_echo.py -v
```

## Pipeline

The `pipeline/generate_tasks.py` creates task scaffolding (Dockerfile, task.toml, instruction.md, test.sh, JSON lists). Feature tests, instructions, and patches are handcrafted per task.

## Base Commit

All tasks target Click v8.5.1: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`

## Audit

See [AUDIT_REPORT.md](AUDIT_REPORT.md) for complete validation details, regression analysis, and readiness checklist.