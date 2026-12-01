# Pipeline run report

## Metrics

- model: opencode/deepseek-v4.1-flash-free
- requested: 2
- accepted: 2
- attempts: 5
- rejected: 3
- errors: 0
- model_calls: 12
- model_errors: 3
- model_seconds: 2640

## Attempts

| Area | Try | Task | Outcome | Reason |
|---|---|---|---|---|
| testing | 1 | record-prompt-interactions | rejected | feature_fail |
| testing | 2 | record-prompt-interactions | rejected | feature_fail |
| testing | 3 | record-prompt-interactions | rejected | feature_fail |
| testing | 4 | record-prompt-interactions | accepted |  |
| files | 1 | echo-width-and-hanging-indent | accepted |  |

## record-prompt-interactions

- Fail-to-pass: 15; pass-to-pass: 2438
- Mutation score: 0.83 (10 of 12 sampled faults detected)
- Closest existing task by word overlap: preserve-help-line-breaks (0.16)
- Upstream novelty: NOT CHECKED (manual review needed)
- Human review of requirements against tests: NOT DONE

| Requirement | Tests |
|---|---|
| R1 | test_r1_confirm_records_raw_entered_value<br>test_r1_none_prompt_is_normalized_to_empty_string<br>test_r1_one_trailing_newline_is_removed[\n]<br>test_r1_one_trailing_newline_is_removed[\r\n]<br>test_r1_record_prompts_uses_truthiness_and_default_is_disabled<br>test_r1_value_keeps_surrounding_spaces<br>test_r1_visible_prompts_record_exact_prompt_and_value |
| R2 | test_r2_hidden_prompt_records_hidden_and_hides_input<br>test_r2_password_option_records_hidden_prompts |
| R3 | test_r3_direct_stdin_read_does_not_create_a_record<br>test_r3_mixed_prompts_are_recorded_in_call_order<br>test_r3_prompt_records_are_tuple_and_prompt_record_is_frozen |
| R4 | test_r4_earlier_records_survive_later_exhaustion<br>test_r4_exhausted_stdin_contributes_no_record[False]<br>test_r4_exhausted_stdin_contributes_no_record[True] |
| R5 (unchanged behaviour; may pass before the change) | test_r5_default_runner_prompt_output_is_unchanged<br>test_r5_echo_stdin_still_echoes_stdin |
| R6 (unchanged behaviour; may pass before the change) | test_r6_cli_runner_positional_parameters_keep_their_meaning<br>test_r6_result_positional_arguments_keep_their_meaning |

## echo-width-and-hanging-indent

- Fail-to-pass: 20; pass-to-pass: 2455
- Mutation score: 1.00 (12 of 12 sampled faults detected)
- Closest existing task by word overlap: preserve-help-line-breaks (0.21)
- Upstream novelty: NOT CHECKED (manual review needed)
- Human review of requirements against tests: NOT DONE

| Requirement | Tests |
|---|---|
| R1 | test_r1_indent_without_wrapping<br>test_r1_initial_indent_only_applies_to_first_line<br>test_r1_no_reflow_when_width_is_none<br>test_r1_subsequent_indent_applies_to_later_lines |
| R2 | test_r2_long_words_are_not_split<br>test_r2_non_blank_lines_fit_within_width<br>test_r2_wraps_at_whitespace |
| R3 | test_r3_hanging_indent_wraps_exactly<br>test_r3_width_includes_indentation |
| R4 | test_r4_explicit_newlines_wrap_independently<br>test_r4_trailing_newline_creates_unindented_blank_line<br>test_r4_whitespace_only_lines_have_no_indent |
| R5 | test_r5_bytes_with_empty_indents_and_no_width_is_allowed<br>test_r5_indent_with_newline_raises_before_output[kwargs0]<br>test_r5_indent_with_newline_raises_before_output[kwargs1]<br>test_r5_indent_with_newline_raises_before_output[kwargs2]<br>test_r5_indent_with_newline_raises_before_output[kwargs3]<br>test_r5_width_less_than_one_raises_before_output[-1]<br>test_r5_width_less_than_one_raises_before_output[-5]<br>test_r5_width_less_than_one_raises_before_output[0] |
| R6 (unchanged behaviour; may pass before the change) | test_r6_ansi_codes_stripped_for_non_terminal_output<br>test_r6_bytes_default_newline_and_flush<br>test_r6_bytes_nl_false_has_no_added_newline<br>test_r6_color_true_keeps_ansi_codes<br>test_r6_err_selects_stderr<br>test_r6_text_default_newline_and_flush<br>test_r6_text_nl_false_has_no_added_newline<br>test_r6_text_nl_true_appends_exactly_one_newline |
