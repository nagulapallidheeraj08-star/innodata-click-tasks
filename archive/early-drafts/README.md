# Early drafts: not part of the submission

These files were made before the automated pipeline, using hand-directed prompts.
They are kept as a record. Do not use them as tasks. The submitted tasks are in
`generated/`. Paths mentioned inside these older files may no longer be correct.

Findings from a check on 1 December 2026. The four tasks other than
`get-usage-in-info-dict` were checked on a local copy of Click, not in Docker.

| Draft | Finding |
|---|---|
| ellipsis-multiple-metavars | Its solution patch is identical to the epilog draft's. It breaks 4 tests in `tests/test_info_dict.py`. Its listed regression tests do not exist |
| epilog-without-indentation | Same problems as above |
| set-frozenset-parameter-types | Its own solution fails at least 15 of 25 feature tests. All 10 listed regression tests do not exist |
| force-color-no-color-support | The 12 feature tests passed and Click's tests had no failures. It has no `grade.py` and was not validated in Harbor |
| get-usage-in-info-dict | Passed Harbor earlier. Public pull request [#3809](https://github.com/pallets/click/pull/3809) adds the same core line |

The four drafts other than `get-usage-in-info-dict` also use a different format
for their test lists and have no `grade.py`.

`generate_tasks.py` is an old scaffold. **Do not run it:** it can overwrite
files. `apply_set_frozenset.py` and `AUDIT_REPORT.md` are also outdated.
