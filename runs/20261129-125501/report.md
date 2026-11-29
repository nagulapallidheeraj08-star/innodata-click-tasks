# Pipeline run report

## Metrics

- model: opencode/deepseek-v4.1-flash-free
- requested: 1
- accepted: 1
- attempts: 3
- rejected: 2
- errors: 0
- model_calls: 5
- model_errors: 0
- model_seconds: 761

## Attempts

| Area | Try | Task | Outcome | Reason |
|---|---|---|---|---|
| files | 1 | atomic-write-backups | rejected | regression |
| files | 2 | atomic-write-backups | rejected | weak_tests |
| files | 3 | atomic-write-backups | accepted |  |

## atomic-write-backups

- Fail-to-pass: 19; pass-to-pass: 2437
- Mutation score: 0.75 (9 of 12 sampled faults detected)
- Closest existing task by word overlap: get-usage-in-info-dict (0.05)
- Upstream novelty: NOT CHECKED (manual review needed)
- Human review of requirements against tests: NOT DONE

| Requirement | Tests that fail before and pass after |
|---|---|
| R1 | test_r1_backup_false_does_not_create_backup<br>test_r1_backup_is_keyword_only_bool_default_false |
| R2 | test_r2_atomic_backup_preserves_previous_contents<br>test_r2_backup_path_uses_os_fspath<br>test_r2_backup_wrapper_state_is_annotated<br>test_r2_docstring_documents_backup_before_atomic_replacement<br>test_r2_missing_target_creates_no_backup |
| R3 | test_r3_existing_backup_is_overwritten_with_regular_file |
| R4 | test_r4_backup_rejects_dash_filename<br>test_r4_backup_requires_atomic_and_preserves_existing_target<br>test_r4_backup_requires_writable_mode<br>test_r4_invalid_backup_creates_no_files |
| R5 | test_r5_backup_option_is_annotated_on_a_helper_class<br>test_r5_lazy_close_intelligently_applies_backup<br>test_r5_lazy_context_manager_applies_backup<br>test_r5_lazy_never_opened_creates_no_backup<br>test_r5_lazy_validates_backup_immediately |
| R6 | test_r6_backup_failure_in_context_manager_raises<br>test_r6_backup_failure_raises_oserror_and_preserves_target |
