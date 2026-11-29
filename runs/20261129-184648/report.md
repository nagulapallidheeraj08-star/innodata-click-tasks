# Pipeline run report

## Metrics

- model: opencode/deepseek-v4.1-flash-free
- requested: 3
- accepted: 3
- attempts: 7
- rejected: 3
- errors: 1
- model_calls: 12
- model_errors: 0
- model_seconds: 1915

## Attempts

| Area | Try | Task | Outcome | Reason |
|---|---|---|---|---|
| files | 1 | atomic-open-file-backup | rejected | regression |
| files | 2 | atomic-open-file-backup | accepted |  |
| completion | 1 | ranked-completion-result-policies | accepted |  |
| terminal | 1 | terminal-hyperlink-styling | rejected | feature_fail |
| terminal | 2 | terminal-hyperlink-styling | rejected | feature_fail |
| terminal | 3 | terminal-hyperlink-styling | error |  |
| terminal | 4 | terminal-hyperlink-styling | accepted |  |

## atomic-open-file-backup

- Fail-to-pass: 12; pass-to-pass: 2438
- Mutation score: 0.92 (11 of 12 sampled faults detected)
- Closest existing task by word overlap: preserve-help-line-breaks (0.15)
- Upstream novelty: NOT CHECKED (manual review needed)
- Human review of requirements against tests: NOT DONE

| Requirement | Tests |
|---|---|
| R1 | test_r1_atomic_backup_preserves_previous_contents<br>test_r1_backup_copy_failure_raises_oserror<br>test_r1_backup_only_on_first_close<br>test_r1_backup_uses_target_contents_at_close |
| R2 | test_r2_missing_target_creates_no_backup<br>test_r2_missing_target_leaves_existing_backup_unchanged<br>test_r2_target_deleted_before_close_creates_no_backup |
| R3 | test_r3_backup_without_atomic_does_not_create_target<br>test_r3_backup_without_atomic_leaves_existing_target_unchanged<br>test_r3_standard_stream_with_backup_raises_value_error |
| R4 | test_r4_lazy_backup_deferred_until_close<br>test_r4_unopened_lazy_file_creates_no_backup |
| R5 (unchanged behaviour; may pass before the change) | test_r5_atomic_without_backup_creates_no_backup<br>test_r5_atomic_without_backup_leaves_existing_backup_unchanged |
| R6 (unchanged behaviour; may pass before the change) | test_r6_plain_write_without_backup_creates_no_backup<br>test_r6_plain_write_without_backup_leaves_existing_backup_unchanged |

## ranked-completion-result-policies

- Fail-to-pass: 17; pass-to-pass: 2442
- Mutation score: 0.92 (11 of 12 sampled faults detected)
- Closest existing task by word overlap: preserve-help-line-breaks (0.12)
- Upstream novelty: NOT CHECKED (manual review needed)
- Human review of requirements against tests: NOT DONE

| Requirement | Tests |
|---|---|
| R1 | test_r1_builtin_subclasses_inherit_default_policies[BashComplete]<br>test_r1_builtin_subclasses_inherit_default_policies[FishComplete]<br>test_r1_builtin_subclasses_inherit_default_policies[PowerShellComplete]<br>test_r1_builtin_subclasses_inherit_default_policies[ZshComplete]<br>test_r1_defaults_return_same_items_unchanged |
| R2 | test_r2_filter_completions_by_case_sensitive_prefix |
| R3 | test_r3_deduplicate_by_type_and_value_preserving_first |
| R4 | test_r4_sort_rejects_non_integer_priority[float]<br>test_r4_sort_rejects_non_integer_priority[list]<br>test_r4_sort_rejects_non_integer_priority[str]<br>test_r4_sort_stably_by_descending_priority |
| R5 | test_r5_complete_uses_prepared_completions<br>test_r5_limit_applies_after_filter_deduplicate_and_sort<br>test_r5_limit_larger_than_available_keeps_all_items<br>test_r5_negative_limit_raises_value_error<br>test_r5_none_limit_keeps_all_items<br>test_r5_zero_limit_returns_empty_list |
| R6 (unchanged behaviour; may pass before the change) | test_r6_builtin_complete_output_unchanged[BashComplete-1-plain,alpha\ndir,mydir\nplain,alpha\nplain,colon:value]<br>test_r6_builtin_complete_output_unchanged[FishComplete-a-plain,alpha\tAlpha help\ndir,mydir\nplain,alpha\tDuplicate\nplain,colon:value\thas: colon]<br>test_r6_builtin_complete_output_unchanged[PowerShellComplete-1-plain\nalpha\nAlpha help\ndir\nmydir\n_\nplain\nalpha\nDuplicate\nplain\ncolon:value\nhas: colon]<br>test_r6_builtin_complete_output_unchanged[ZshComplete-1-plain\nalpha\nAlpha help\ndir\nmydir\n_\nplain\nalpha\nDuplicate\nplain\ncolon\\:value\nhas: colon]<br>test_r6_source_vars_unchanged[BashComplete]<br>test_r6_source_vars_unchanged[FishComplete]<br>test_r6_source_vars_unchanged[PowerShellComplete]<br>test_r6_source_vars_unchanged[ZshComplete] |

## terminal-hyperlink-styling

- Fail-to-pass: 95; pass-to-pass: 2440
- Mutation score: 1.00 (12 of 12 sampled faults detected)
- Closest existing task by word overlap: atomic-open-file-backup (0.17)
- Upstream novelty: NOT CHECKED (manual review needed)
- Human review of requirements against tests: NOT DONE

| Requirement | Tests |
|---|---|
| R1 | test_r1_link_wraps_existing_style_output_without_changing_it<br>test_r1_link_wraps_text_with_reset_inside_hyperlink<br>test_r1_reset_false_only_affects_sgr_inside_link |
| R2 | test_r2_link_id_sets_only_opening_parameters |
| R3 | test_r3_link_id_rejects_c0_controls_and_del[\n]<br>test_r3_link_id_rejects_c0_controls_and_del[\r]<br>test_r3_link_id_rejects_c0_controls_and_del[\t]<br>test_r3_link_id_rejects_c0_controls_and_del[\x00]<br>test_r3_link_id_rejects_c0_controls_and_del[\x01]<br>test_r3_link_id_rejects_c0_controls_and_del[\x02]<br>test_r3_link_id_rejects_c0_controls_and_del[\x03]<br>test_r3_link_id_rejects_c0_controls_and_del[\x04]<br>test_r3_link_id_rejects_c0_controls_and_del[\x05]<br>test_r3_link_id_rejects_c0_controls_and_del[\x06]<br>test_r3_link_id_rejects_c0_controls_and_del[\x07]<br>test_r3_link_id_rejects_c0_controls_and_del[\x08]<br>test_r3_link_id_rejects_c0_controls_and_del[\x0b]<br>test_r3_link_id_rejects_c0_controls_and_del[\x0c]<br>test_r3_link_id_rejects_c0_controls_and_del[\x0e]<br>test_r3_link_id_rejects_c0_controls_and_del[\x0f]<br>test_r3_link_id_rejects_c0_controls_and_del[\x10]<br>test_r3_link_id_rejects_c0_controls_and_del[\x11]<br>test_r3_link_id_rejects_c0_controls_and_del[\x12]<br>test_r3_link_id_rejects_c0_controls_and_del[\x13]<br>test_r3_link_id_rejects_c0_controls_and_del[\x14]<br>test_r3_link_id_rejects_c0_controls_and_del[\x15]<br>test_r3_link_id_rejects_c0_controls_and_del[\x16]<br>test_r3_link_id_rejects_c0_controls_and_del[\x17]<br>test_r3_link_id_rejects_c0_controls_and_del[\x18]<br>test_r3_link_id_rejects_c0_controls_and_del[\x19]<br>test_r3_link_id_rejects_c0_controls_and_del[\x1a]<br>test_r3_link_id_rejects_c0_controls_and_del[\x1b]<br>test_r3_link_id_rejects_c0_controls_and_del[\x1c]<br>test_r3_link_id_rejects_c0_controls_and_del[\x1d]<br>test_r3_link_id_rejects_c0_controls_and_del[\x1e]<br>test_r3_link_id_rejects_c0_controls_and_del[\x1f]<br>test_r3_link_id_rejects_c0_controls_and_del[\x7f]<br>test_r3_link_id_rejects_colon_and_semicolon[:]<br>test_r3_link_id_rejects_colon_and_semicolon[:guide]<br>test_r3_link_id_rejects_colon_and_semicolon[;]<br>test_r3_link_id_rejects_colon_and_semicolon[guide:1]<br>test_r3_link_id_rejects_colon_and_semicolon[guide;1]<br>test_r3_link_id_rejects_colon_and_semicolon[guide;]<br>test_r3_link_id_rejects_non_string_or_empty[0]<br>test_r3_link_id_rejects_non_string_or_empty[True]<br>test_r3_link_id_rejects_non_string_or_empty[]<br>test_r3_link_id_rejects_non_string_or_empty[guide]<br>test_r3_link_id_rejects_non_string_or_empty[link_id4]<br>test_r3_link_id_requires_link[kwargs0]<br>test_r3_link_id_requires_link[kwargs1]<br>test_r3_link_rejects_c0_controls_and_del[\n]<br>test_r3_link_rejects_c0_controls_and_del[\r]<br>test_r3_link_rejects_c0_controls_and_del[\t]<br>test_r3_link_rejects_c0_controls_and_del[\x00]<br>test_r3_link_rejects_c0_controls_and_del[\x01]<br>test_r3_link_rejects_c0_controls_and_del[\x02]<br>test_r3_link_rejects_c0_controls_and_del[\x03]<br>test_r3_link_rejects_c0_controls_and_del[\x04]<br>test_r3_link_rejects_c0_controls_and_del[\x05]<br>test_r3_link_rejects_c0_controls_and_del[\x06]<br>test_r3_link_rejects_c0_controls_and_del[\x07]<br>test_r3_link_rejects_c0_controls_and_del[\x08]<br>test_r3_link_rejects_c0_controls_and_del[\x0b]<br>test_r3_link_rejects_c0_controls_and_del[\x0c]<br>test_r3_link_rejects_c0_controls_and_del[\x0e]<br>test_r3_link_rejects_c0_controls_and_del[\x0f]<br>test_r3_link_rejects_c0_controls_and_del[\x10]<br>test_r3_link_rejects_c0_controls_and_del[\x11]<br>test_r3_link_rejects_c0_controls_and_del[\x12]<br>test_r3_link_rejects_c0_controls_and_del[\x13]<br>test_r3_link_rejects_c0_controls_and_del[\x14]<br>test_r3_link_rejects_c0_controls_and_del[\x15]<br>test_r3_link_rejects_c0_controls_and_del[\x16]<br>test_r3_link_rejects_c0_controls_and_del[\x17]<br>test_r3_link_rejects_c0_controls_and_del[\x18]<br>test_r3_link_rejects_c0_controls_and_del[\x19]<br>test_r3_link_rejects_c0_controls_and_del[\x1a]<br>test_r3_link_rejects_c0_controls_and_del[\x1b]<br>test_r3_link_rejects_c0_controls_and_del[\x1c]<br>test_r3_link_rejects_c0_controls_and_del[\x1d]<br>test_r3_link_rejects_c0_controls_and_del[\x1e]<br>test_r3_link_rejects_c0_controls_and_del[\x1f]<br>test_r3_link_rejects_c0_controls_and_del[\x7f]<br>test_r3_link_rejects_non_string_or_empty[0]<br>test_r3_link_rejects_non_string_or_empty[1.5]<br>test_r3_link_rejects_non_string_or_empty[True]<br>test_r3_link_rejects_non_string_or_empty[]<br>test_r3_link_rejects_non_string_or_empty[https://example.com]<br>test_r3_link_rejects_non_string_or_empty[link5]<br>test_r3_none_values_are_accepted_without_hyperlink<br>test_r3_valid_printable_link_and_id_are_accepted |
| R4 | test_r4_secho_forwards_link_and_link_id_to_style |
| R5 | test_r5_unstyle_removes_hyperlink_from_style_output<br>test_r5_unstyle_removes_osc8_and_sgr_but_keeps_other_text<br>test_r5_unstyle_removes_raw_osc8_sequences |
| R6 (unchanged behaviour; may pass before the change) | test_r6_confirm_default_text_and_value_unchanged<br>test_r6_existing_style_and_unstyle_output_unchanged<br>test_r6_progressbar_default_output_unchanged<br>test_r6_prompt_default_text_and_value_unchanged<br>test_r6_secho_default_output_unchanged |
