# Record prompt interactions in CliRunner

Adds an opt-in mode to CliRunner that records every interactive prompt, including hidden password prompts, as structured PromptRecord objects on the Result. Tests can assert prompt text, responses, ordering, and hidden/visible status without parsing mixed terminal output. Recording is disabled by default, so existing prompt output and result behavior remain unchanged.

## Interface

New public frozen dataclass in `click.testing`: `PromptRecord(prompt: str, value: str, hidden: bool = False)`. New keyword-only parameter on `CliRunner.__init__`: `record_prompts: bool = False`, placed after `capture` and stored as `self.record_prompts`; existing five positional parameters keep their meanings. New keyword-only parameter on `Result.__init__`: `prompt_records: cabc.Sequence[PromptRecord] = ()`, placed after `exc_info` and stored as `self.prompt_records: tuple[PromptRecord, ...]`. `CliRunner.invoke` and `CliRunner.isolation` public signatures are unchanged. When disabled, `result.prompt_records == ()`. No new exception types are introduced; `record_prompts` is interpreted by truthiness.

## Requirements

- **R1** With `CliRunner(record_prompts=True)`, each successfully completed visible `click.prompt` or `click.confirm` call appends one `PromptRecord` to `result.prompt_records`; `record.prompt` is the exact prompt string passed to the prompt function with `None` normalized to `""`, `record.value` is the decoded input returned by the prompt with one trailing `\r\n` or `\n` removed, and `record.hidden` is `False`.
- **R2** Hidden prompts such as `click.prompt(..., hide_input=True)` and `click.password_option()` append `PromptRecord(..., hidden=True)` using the same prompt-text and decoded-value rules as R1; their input remains absent from captured output, as it is today.
- **R3** `result.prompt_records` is a tuple in prompt-call order across mixed visible and hidden prompts, containing records only for prompt calls; direct reads from `sys.stdin` do not create records, and assigning to a `PromptRecord` field raises `dataclasses.FrozenInstanceError`.
- **R4** If stdin is exhausted before a visible or hidden prompt returns a value, that prompt contributes no `PromptRecord`; existing exception and exit-code handling in `CliRunner.invoke` is otherwise unchanged.
- **R5** With the default `CliRunner()` or `record_prompts=False`, a command using visible prompts, confirmation prompts, and hidden prompts produces the same `result.output`, `result.stdout`, `result.stderr`, and `result.exit_code` as the current implementation, and `echo_stdin=True` still echoes exactly as before.
- **R6** Existing construction calls remain valid: the five positional `CliRunner` parameters `charset`, `env`, `echo_stdin`, `catch_exceptions`, and `capture` keep their current meanings, and existing `Result` positional arguments through `exc_info` keep their current meanings; the new parameters are keyword-only with defaults.

This is the Click repository, in `/click`. Behaviour that you are not asked to change must stay the same, and the existing tests must keep passing. Changes to existing tests are discarded before grading.
