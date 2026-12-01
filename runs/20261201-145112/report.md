# Pipeline run report

## Metrics

- model: opencode/deepseek-v4.1-flash-free
- requested: 2
- accepted: 2
- attempts: 3
- rejected: 1
- errors: 0
- model_calls: 7
- model_errors: 0
- model_seconds: 881

## Attempts

| Area | Try | Task | Outcome | Reason |
|---|---|---|---|---|
| errors | 1 | bad-parameter-value-suggestions | accepted |  |
| files | 1 | atomic-file-writes-with-backups | rejected | regression |
| files | 2 | atomic-file-writes-with-backups | accepted |  |

## bad-parameter-value-suggestions

- Fail-to-pass: 11; pass-to-pass: 2436
- Mutation score: 0.92 (11 of 12 sampled faults detected)
- Closest existing task by word overlap: duration-param-type (0.15)
- Upstream novelty: NOT CHECKED (manual review needed)
- Human review of requirements against tests: NOT DONE

| Requirement | Tests |
|---|---|
| R1 | test_r1_explicit_none_arguments_are_accepted<br>test_r1_new_arguments_default_to_none_and_are_keyword_only |
| R2 | test_r2_single_close_match_is_appended<br>test_r2_zero_value_is_matched_as_a_string |
| R3 | test_r3_at_most_three_close_matches_are_suggested<br>test_r3_three_close_matches_are_sorted_lexicographically<br>test_r3_two_close_matches_use_plural_form |
| R4 | test_r4_empty_possibilities_skip_matching<br>test_r4_no_close_match_adds_no_suggestion<br>test_r4_none_value_skips_matching<br>test_r4_omitted_possibilities_skip_matching |
| R5 (unchanged behaviour; may pass before the change) | test_r5_existing_bad_parameter_output_is_unchanged<br>test_r5_existing_missing_parameter_output_is_unchanged |

## atomic-file-writes-with-backups

- Fail-to-pass: 17; pass-to-pass: 2435
- Mutation score: 1.00 (12 of 12 sampled faults detected)
- Closest existing task by word overlap: bad-parameter-value-suggestions (0.11)
- Upstream novelty: NOT CHECKED (manual review needed)
- Human review of requirements against tests: NOT DONE

| Requirement | Tests |
|---|---|
| R1 | test_r1_binary_write_mode<br>test_r1_encoding_parameter_is_honored<br>test_r1_filesystem_errors_propagate_as_oserror<br>test_r1_import_and_write<br>test_r1_pathlike_filename_and_default_mode<br>test_r1_read_only_and_append_modes_raise_value_error[a+]<br>test_r1_read_only_and_append_modes_raise_value_error[a]<br>test_r1_read_only_and_append_modes_raise_value_error[ab]<br>test_r1_read_only_and_append_modes_raise_value_error[r]<br>test_r1_read_only_and_append_modes_raise_value_error[rb] |
| R2 | test_r2_existing_backup_is_overwritten_with_original<br>test_r2_existing_file_backup_content_and_mode |
| R3 | test_r3_dash_filename_does_not_create_backup<br>test_r3_missing_target_creates_no_backup |
| R4 | test_r4_custom_backup_suffix |
| R5 | test_r5_empty_suffix_checked_before_filesystem_access<br>test_r5_empty_suffix_raises_and_preserves_target |
| R6 (unchanged behaviour; may pass before the change) | test_r6_open_file_atomic_has_no_backup |
