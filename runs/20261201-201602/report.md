# Pipeline run report

## Metrics

- model: opencode/deepseek-v4.1-flash-free
- requested: 1
- accepted: 1
- attempts: 1
- rejected: 0
- errors: 0
- model_calls: 3
- model_errors: 0
- model_seconds: 575

## Attempts

| Area | Try | Task | Outcome | Reason |
|---|---|---|---|---|
| terminal | 1 | osc8-hyperlink-styling | accepted |  |

## osc8-hyperlink-styling

- Fail-to-pass: 32; pass-to-pass: 2436
- Mutation score: 1.00 (12 of 12 sampled faults detected)
- Closest existing task by word overlap: opt-in-output-chunk-recording (0.14)
- Upstream novelty: NOT CHECKED (manual review needed)
- Human review of requirements against tests: NOT DONE

| Requirement | Tests |
|---|---|
| R1 | test_r1_style_link_with_no_other_styles |
| R2 | test_r2_all_style_codes_precede_osc8_open<br>test_r2_style_link_places_osc8_after_sgr_and_before_reset |
| R3 | test_r3_secho_link_err_writes_styled_text_to_stderr<br>test_r3_secho_link_writes_styled_text_to_stdout |
| R4 | test_r4_unstyle_strip_bel_terminated_link_sequences<br>test_r4_unstyle_strip_independent_open_and_close_sequences<br>test_r4_unstyle_strip_links_from_styled_text<br>test_r4_unstyle_strip_mixed_link_sequences_and_keep_other_text<br>test_r4_unstyle_without_strip_links_keeps_link_sequences |
| R5 | test_r5_link_none_preserves_existing_style_output<br>test_r5_nonempty_link_is_inserted_verbatim<br>test_r5_secho_rejects_invalid_link_before_writing[\n]<br>test_r5_secho_rejects_invalid_link_before_writing[\r]<br>test_r5_secho_rejects_invalid_link_before_writing[\x07]<br>test_r5_secho_rejects_invalid_link_before_writing[\x1b]<br>test_r5_secho_rejects_invalid_link_before_writing[]<br>test_r5_secho_rejects_invalid_link_before_writing[https://example.com/\n]<br>test_r5_secho_rejects_invalid_link_before_writing[https://example.com/\r]<br>test_r5_secho_rejects_invalid_link_before_writing[https://example.com/\x07]<br>test_r5_secho_rejects_invalid_link_before_writing[https://example.com/\x1b\x07\r\n]<br>test_r5_secho_rejects_invalid_link_before_writing[https://example.com/\x1b]<br>test_r5_style_rejects_invalid_link[\n]<br>test_r5_style_rejects_invalid_link[\r]<br>test_r5_style_rejects_invalid_link[\x07]<br>test_r5_style_rejects_invalid_link[\x1b]<br>test_r5_style_rejects_invalid_link[]<br>test_r5_style_rejects_invalid_link[https://example.com/\n]<br>test_r5_style_rejects_invalid_link[https://example.com/\r]<br>test_r5_style_rejects_invalid_link[https://example.com/\x07]<br>test_r5_style_rejects_invalid_link[https://example.com/\x1b\x07\r\n]<br>test_r5_style_rejects_invalid_link[https://example.com/\x1b] |
| R6 (unchanged behaviour; may pass before the change) | test_r6_style_without_link_is_unchanged<br>test_r6_unstyle_without_strip_links_is_unchanged |
