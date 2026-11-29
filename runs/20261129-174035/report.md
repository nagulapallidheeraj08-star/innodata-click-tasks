# Pipeline run report

## Metrics

- model: opencode/deepseek-v4.1-flash-free
- requested: 3
- accepted: 2
- attempts: 8
- rejected: 6
- errors: 0
- model_calls: 14
- model_errors: 0
- model_seconds: 2055

## Attempts

| Area | Try | Task | Outcome | Reason |
|---|---|---|---|---|
| errors | 1 | structured-usage-error-reports | rejected | regression |
| errors | 2 | structured-usage-error-reports | rejected | feature_fail |
| errors | 3 | structured-usage-error-reports | rejected | regression |
| errors | 4 | structured-usage-error-reports | rejected | feature_fail |
| errors | 5 | structured-usage-error-reports | rejected | feature_fail |
| errors | 6 | structured-usage-error-reports | rejected | feature_fail |
| types | 1 | duration-param-type | accepted |  |
| help | 1 | preserve-help-line-breaks | accepted |  |

## duration-param-type

- Fail-to-pass: 27; pass-to-pass: 2435
- Mutation score: 1.00 (12 of 12 sampled faults detected)
- Closest existing task by word overlap: get-usage-in-info-dict (0.06)
- Upstream novelty: NOT CHECKED (manual review needed)
- Human review of requirements against tests: NOT DONE

| Requirement | Tests |
|---|---|
| R1 | test_r1_convert_parses_string_and_passes_through_timedelta |
| R2 | test_r2_parses_and_sums_duration_tokens[1 h 30 m-expected4]<br>test_r2_parses_and_sums_duration_tokens[1H30M-expected1]<br>test_r2_parses_and_sums_duration_tokens[1W2D3H4M5S6MS7US-expected6]<br>test_r2_parses_and_sums_duration_tokens[1h 30m-expected0]<br>test_r2_parses_and_sums_duration_tokens[1w2d-expected3]<br>test_r2_parses_and_sums_duration_tokens[1w2d3h4m5s6ms7us-expected5]<br>test_r2_parses_and_sums_duration_tokens[90m-expected2] |
| R3 | test_r3_parses_integer_and_decimal_quantities[0.25s-expected3]<br>test_r3_parses_integer_and_decimal_quantities[1.5 h-expected1]<br>test_r3_parses_integer_and_decimal_quantities[1.5h-expected0]<br>test_r3_parses_integer_and_decimal_quantities[250ms-expected2] |
| R4 | test_r4_malformed_duration_raises_bad_parameter_with_exact_message[-1h]<br>test_r4_malformed_duration_raises_bad_parameter_with_exact_message[1.5]<br>test_r4_malformed_duration_raises_bad_parameter_with_exact_message[10]<br>test_r4_malformed_duration_raises_bad_parameter_with_exact_message[10x]<br>test_r4_malformed_duration_raises_bad_parameter_with_exact_message[1h 30]<br>test_r4_malformed_duration_raises_bad_parameter_with_exact_message[1h garbage]<br>test_r4_malformed_duration_raises_bad_parameter_with_exact_message[1h,30m]<br>test_r4_malformed_duration_raises_bad_parameter_with_exact_message[1h-30m]<br>test_r4_malformed_duration_raises_bad_parameter_with_exact_message[1h30]<br>test_r4_malformed_duration_raises_bad_parameter_with_exact_message[1h30m!]<br>test_r4_malformed_duration_raises_bad_parameter_with_exact_message[] |
| R5 | test_r5_get_metavar<br>test_r5_name<br>test_r5_repr<br>test_r5_to_info_dict |
| R6 (unchanged behaviour; may pass before the change) | test_r6_choice_behavior_unchanged |

## preserve-help-line-breaks

- Fail-to-pass: 9; pass-to-pass: 2437
- Mutation score: 0.75 (9 of 12 sampled faults detected)
- Closest existing task by word overlap: duration-param-type (0.11)
- Upstream novelty: NOT CHECKED (manual review needed)
- Human review of requirements against tests: NOT DONE

| Requirement | Tests |
|---|---|
| R1 | test_r1_preserve_line_breaks_formatter_option_changes_write_text |
| R2 | test_r2_preserve_line_breaks_indents_every_wrapped_line<br>test_r2_preserve_line_breaks_keeps_raw_blocks_unwrapped<br>test_r2_preserve_line_breaks_wraps_each_source_line_independently |
| R3 | test_r3_preserve_line_breaks_keeps_blank_lines_as_paragraph_breaks |
| R4 | test_r4_command_help_and_epilog_preserve_manual_line_breaks<br>test_r4_context_preserve_line_breaks_resolves_and_inherits<br>test_r4_group_sections_keep_existing_layout<br>test_r4_make_formatter_passes_keyword_only_when_enabled |
| R5 (unchanged behaviour; may pass before the change) | test_r5_default_command_help_is_unchanged<br>test_r5_default_help_formatter_text_and_write_dl_are_unchanged<br>test_r5_to_info_dict_has_no_preserve_line_breaks_key |
