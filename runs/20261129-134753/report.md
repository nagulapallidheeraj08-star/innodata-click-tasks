# Pipeline run report

## Metrics

- model: opencode/deepseek-v4.1-flash-free
- requested: 1
- accepted: 1
- attempts: 2
- rejected: 1
- errors: 0
- model_calls: 4
- model_errors: 0
- model_seconds: 597

## Attempts

| Area | Try | Task | Outcome | Reason |
|---|---|---|---|---|
| files | 1 | open-file-create-parents | rejected | feature_fail |
| files | 2 | open-file-create-parents | accepted |  |

## open-file-create-parents

- Fail-to-pass: 29; pass-to-pass: 2435
- Mutation score: 0.75 (9 of 12 sampled faults detected)
- Closest existing task by word overlap: get-usage-in-info-dict (0.04)
- Upstream novelty: NOT CHECKED (manual review needed)
- Human review of requirements against tests: NOT DONE

| Requirement | Tests that fail before and pass after |
|---|---|
| R1 | test_r1_default_and_explicit_false_do_not_create_parents<br>test_r1_false_preserves_lazy_and_atomic_behavior<br>test_r1_false_preserves_return_type_and_write_behavior |
| R2 | test_r2_creates_all_missing_parents_recursively<br>test_r2_lazy_defers_parent_creation_until_first_access<br>test_r2_modes_containing_w_a_or_x_create_parents[a+]<br>test_r2_modes_containing_w_a_or_x_create_parents[a]<br>test_r2_modes_containing_w_a_or_x_create_parents[ab]<br>test_r2_modes_containing_w_a_or_x_create_parents[w+]<br>test_r2_modes_containing_w_a_or_x_create_parents[wb]<br>test_r2_modes_containing_w_a_or_x_create_parents[x+]<br>test_r2_modes_containing_w_a_or_x_create_parents[x]<br>test_r2_modes_containing_w_a_or_x_create_parents[xb] |
| R3 | test_r3_dash_with_create_parents_has_no_effect<br>test_r3_existing_parent_is_untouched<br>test_r3_plain_filename_creates_no_directory<br>test_r3_read_only_or_non_write_modes_do_not_create_parents[r+]<br>test_r3_read_only_or_non_write_modes_do_not_create_parents[r]<br>test_r3_read_only_or_non_write_modes_do_not_create_parents[rb+]<br>test_r3_read_only_or_non_write_modes_do_not_create_parents[rb] |
| R4 | test_r4_cleanup_keeps_nonempty_created_directories<br>test_r4_cleanup_removes_directories_deepest_first<br>test_r4_lazy_non_oserror_propagates_unchanged_and_cleans_up<br>test_r4_lazy_opening_oserror_is_fileerror_and_cleans_up<br>test_r4_lazy_parent_creation_oserror_is_fileerror_and_cleans_up<br>test_r4_opening_failure_removes_created_directories<br>test_r4_parent_creation_failure_removes_created_directories |
| R5 | test_r5_atomic_write_creates_parents_and_replaces_target<br>test_r5_binary_success_returns_file_like_object |
