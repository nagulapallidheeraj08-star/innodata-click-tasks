import dataclasses
import os
import sys

import pytest

import click


def make_prompt_cli(prompt_text="Name", **prompt_kwargs):
    @click.command()
    def cli():
        click.prompt(prompt_text, **prompt_kwargs)

    return cli


def test_r1_visible_prompt_records_prompt_and_value():
    @click.command()
    def cli():
        click.prompt("Name", prompt_suffix="")

    result = click.testing.CliRunner(record_prompts=True).invoke(
        cli, input="Alice\n"
    )

    assert result.exit_code == 0
    assert result.prompt_records == (
        click.testing.PromptRecord(prompt="Name", value="Alice", hidden=False),
    )


def test_r1_confirm_records_raw_entered_value():
    @click.command()
    def cli():
        click.confirm("Continue?", show_default=False, prompt_suffix="")

    result = click.testing.CliRunner(record_prompts=True).invoke(
        cli, input="y\n"
    )

    assert result.exit_code == 0
    assert result.prompt_records == (
        click.testing.PromptRecord(prompt="Continue?", value="y", hidden=False),
    )


def test_r1_none_prompt_is_normalized_to_empty_string():
    @click.command()
    def cli():
        click.prompt(None, prompt_suffix="")

    result = click.testing.CliRunner(record_prompts=True).invoke(
        cli, input="value\n"
    )

    assert result.exit_code == 0
    assert len(result.prompt_records) == 1
    assert result.prompt_records[0].prompt == ""
    assert result.prompt_records[0].value == "value"
    assert result.prompt_records[0].hidden is False


@pytest.mark.parametrize("line_ending", ["\n", "\r\n"])
def test_r1_one_trailing_newline_is_removed(line_ending):
    cli = make_prompt_cli("Data", prompt_suffix="")

    result = click.testing.CliRunner(record_prompts=True).invoke(
        cli, input=f"contents{line_ending}"
    )

    assert result.exit_code == 0
    assert result.prompt_records[0].value == "contents"


def test_r1_value_is_decoded_with_runner_charset():
    cli = make_prompt_cli("Data", prompt_suffix="")

    result = click.testing.CliRunner("latin-1", record_prompts=True).invoke(
        cli, input="café\n".encode("latin-1")
    )

    assert result.exit_code == 0
    assert result.prompt_records[0].value == "café"


def test_r1_recording_is_disabled_by_default():
    cli = make_prompt_cli("Name", prompt_suffix="")
    runner = click.testing.CliRunner()

    result = runner.invoke(cli, input="Alice\n")

    assert runner.record_prompts is False
    assert result.prompt_records == ()


def test_r1_recording_can_be_explicitly_disabled():
    cli = make_prompt_cli("Name", prompt_suffix="")
    runner = click.testing.CliRunner(record_prompts=False)

    result = runner.invoke(cli, input="Alice\n")

    assert runner.record_prompts is False
    assert result.prompt_records == ()


def test_r1_record_prompts_uses_truthiness():
    cli = make_prompt_cli("Name", prompt_suffix="")

    enabled_runner = click.testing.CliRunner(record_prompts=1)
    enabled_result = enabled_runner.invoke(cli, input="Alice\n")

    assert enabled_runner.record_prompts == 1
    assert len(enabled_result.prompt_records) == 1

    disabled_runner = click.testing.CliRunner(record_prompts="")
    disabled_result = disabled_runner.invoke(cli, input="Alice\n")

    assert disabled_runner.record_prompts == ""
    assert disabled_result.prompt_records == ()


def test_r2_hidden_prompt_is_recorded_and_input_is_not_shown():
    @click.command()
    def cli():
        click.prompt("Password", hide_input=True, prompt_suffix="")

    result = click.testing.CliRunner(record_prompts=True).invoke(
        cli, input="secret\n"
    )

    assert result.exit_code == 0
    assert result.prompt_records == (
        click.testing.PromptRecord(prompt="Password", value="secret", hidden=True),
    )
    assert "secret" not in result.output
    assert "secret" not in result.stdout


def test_r2_password_option_records_hidden_prompts():
    @click.command()
    @click.password_option()
    def cli(password):
        click.echo(f"password_length={len(password)}")

    result = click.testing.CliRunner(record_prompts=True).invoke(
        cli, input="secret\nsecret\n"
    )

    assert result.exit_code == 0
    assert len(result.prompt_records) == 2
    assert tuple(record.value for record in result.prompt_records) == (
        "secret",
        "secret",
    )
    assert all(record.hidden is True for record in result.prompt_records)
    assert "secret" not in result.output
    assert "secret" not in result.stdout


def test_r3_mixed_prompts_are_recorded_in_call_order():
    @click.command()
    def cli():
        first = click.prompt("First", prompt_suffix="")
        second = click.prompt("Second", hide_input=True, prompt_suffix="")
        third = click.confirm("Third?", show_default=False, prompt_suffix="")
        click.echo(f"{first}|{second}|{third}")

    result = click.testing.CliRunner(record_prompts=True).invoke(
        cli, input="one\ntwo\ny\n"
    )

    assert result.exit_code == 0
    assert isinstance(result.prompt_records, tuple)
    assert result.prompt_records == (
        click.testing.PromptRecord(prompt="First", value="one", hidden=False),
        click.testing.PromptRecord(prompt="Second", value="two", hidden=True),
        click.testing.PromptRecord(prompt="Third?", value="y", hidden=False),
    )


def test_r3_direct_stdin_read_does_not_create_prompt_record():
    @click.command()
    def cli():
        sys.stdin.read()

    result = click.testing.CliRunner(record_prompts=True).invoke(
        cli, input="raw input\n"
    )

    assert result.exit_code == 0
    assert result.prompt_records == ()


def test_r3_prompt_record_is_frozen():
    @click.command()
    def cli():
        click.prompt("Name", prompt_suffix="")

    result = click.testing.CliRunner(record_prompts=True).invoke(
        cli, input="Alice\n"
    )
    record = result.prompt_records[0]

    with pytest.raises(dataclasses.FrozenInstanceError):
        record.value = "Other"


def test_r3_prompt_record_constructor_defaults_hidden_to_false():
    record = click.testing.PromptRecord(prompt="Question", value="answer")

    assert record.prompt == "Question"
    assert record.value == "answer"
    assert record.hidden is False


def test_r4_eof_during_visible_prompt_adds_no_record():
    @click.command()
    def cli():
        click.prompt("Name", prompt_suffix="")

    result = click.testing.CliRunner(record_prompts=True).invoke(cli, input="")

    assert result.exit_code == 1
    assert result.exception is not None
    assert result.prompt_records == ()


def test_r4_eof_during_hidden_prompt_adds_no_record():
    @click.command()
    def cli():
        click.prompt("Password", hide_input=True, prompt_suffix="")

    result = click.testing.CliRunner(record_prompts=True).invoke(cli, input="")

    assert result.exit_code == 1
    assert result.exception is not None
    assert result.prompt_records == ()


def test_r4_eof_after_a_prompt_keeps_prior_records_only():
    @click.command()
    def cli():
        click.prompt("First", prompt_suffix="")
        click.prompt("Second", prompt_suffix="")

    result = click.testing.CliRunner(record_prompts=True).invoke(
        cli, input="one\n"
    )

    assert result.exit_code == 1
    assert result.exception is not None
    assert result.prompt_records == (
        click.testing.PromptRecord(prompt="First", value="one", hidden=False),
    )


def test_r5_default_runner_prompt_output_is_unchanged():
    @click.command()
    def cli():
        name = click.prompt("Name")
        confirmed = click.confirm("Continue?", show_default=False)
        password = click.prompt("Password", hide_input=True)
        click.echo(f"name={name} confirmed={confirmed} password={password}")

    result = click.testing.CliRunner().invoke(
        cli, input="Alice\ny\nsecret\n"
    )

    assert result.exit_code == 0
    assert result.output == (
        "Name: Alice\n"
        "Continue?: y\n"
        "Password: \n"
        "name=Alice confirmed=True password=secret\n"
    )
    assert result.stdout == result.output
    assert result.stderr == ""


def test_r5_echo_stdin_prompt_output_is_unchanged():
    @click.command()
    def cli():
        name = click.prompt("Name")
        confirmed = click.confirm("Continue?", show_default=False)
        password = click.prompt("Password", hide_input=True)
        click.echo(f"name={name} confirmed={confirmed} password={password}")

    result = click.testing.CliRunner(echo_stdin=True).invoke(
        cli, input="Alice\ny\nsecret\n"
    )

    assert result.exit_code == 0
    assert result.output == (
        "Name: Alice\n"
        "Continue?: y\n"
        "Password: \n"
        "name=Alice confirmed=True password=secret\n"
    )
    assert result.stdout == result.output
    assert result.stderr == ""


def test_r6_clirunner_positional_parameters_keep_their_meaning():
    @click.command()
    def cli():
        click.echo(os.environ.get("R6_ENV", "missing"))
        click.echo("café")

    runner = click.testing.CliRunner(
        "latin-1", {"R6_ENV": "yes"}, True, False, "sys"
    )

    assert runner.charset == "latin-1"
    assert runner.env == {"R6_ENV": "yes"}
    assert runner.echo_stdin is True
    assert runner.catch_exceptions is False
    assert runner.capture == "sys"

    result = runner.invoke(cli)

    assert result.exit_code == 0
    assert result.output == "yes\ncafé\n"


def test_r6_catch_exceptions_positional_parameter_keeps_its_meaning():
    @click.command()
    def cli():
        raise RuntimeError("boom")

    runner = click.testing.CliRunner("utf-8", {}, False, False, "sys")

    with pytest.raises(RuntimeError, match="boom"):
        runner.invoke(cli)


def test_r6_result_positional_arguments_through_exc_info_keep_their_meaning():
    runner = click.testing.CliRunner("utf-8")

    try:
        raise ValueError("boom")
    except ValueError as error:
        exception = error
        exc_info = sys.exc_info()

    result = click.testing.Result(
        runner,
        b"stdout",
        b"stderr",
        b"stdoutstderr",
        "returned",
        7,
        exception,
        exc_info,
    )

    assert result.runner is runner
    assert result.stdout_bytes == b"stdout"
    assert result.stderr_bytes == b"stderr"
    assert result.output_bytes == b"stdoutstderr"
    assert result.stdout == "stdout"
    assert result.stderr == "stderr"
    assert result.output == "stdoutstderr"
    assert result.return_value == "returned"
    assert result.exit_code == 7
    assert result.exception is exception
    assert result.exc_info is exc_info


def test_r6_new_parameters_are_keyword_only():
    with pytest.raises(TypeError):
        click.testing.CliRunner("utf-8", {}, False, True, "sys", True)

    runner = click.testing.CliRunner()

    with pytest.raises(TypeError):
        click.testing.Result(
            runner, b"", b"", b"", None, 0, None, None, ()
        )
