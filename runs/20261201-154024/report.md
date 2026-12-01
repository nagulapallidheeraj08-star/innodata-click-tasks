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
- model_seconds: 598

## Attempts

| Area | Try | Task | Outcome | Reason |
|---|---|---|---|---|
| testing | 1 | opt-in-output-chunk-recording | accepted |  |

## opt-in-output-chunk-recording

- Fail-to-pass: 6; pass-to-pass: 2436
- Mutation score: 0.92 (11 of 12 sampled faults detected)
- Closest existing task by word overlap: preserve-help-line-breaks (0.14)
- Upstream novelty: NOT CHECKED (manual review needed)
- Human review of requirements against tests: NOT DONE

| Requirement | Tests |
|---|---|
| R1 | test_r1_record_output_chunks_is_keyword_only<br>test_r1_record_output_chunks_omitted_or_false_is_empty_tuple |
| R2 | test_r2_chunks_tag_streams_and_preserve_write_order |
| R3 | test_r3_chunk_bytes_are_exact_and_not_normalized |
| R4 | test_r4_fd_capture_appends_recovered_bytes_as_trailing_chunks<br>test_r4_fd_capture_records_recovered_bytes |
| R5 (unchanged behaviour; may pass before the change) | test_r5_capture_validation_unchanged<br>test_r5_default_result_bytes_text_and_order_unchanged |
