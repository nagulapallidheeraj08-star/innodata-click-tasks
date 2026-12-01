import dataclasses
import os
import sys

import pytest

import click
import click.testing
from click.testing import CliRunner, Result


def test_r1_visible_prompts_record_exact_prompt_and_value():
    @click.command()
    def cli():
        name = click.prompt("Name")
        confirmed = click.confirm("Continue?")
        click.echo(f"{name}:{confirmed}")

    result = CliRunner(record_prompts=True).invoke(cli, input="Alice\ny\n")

    assert result.exit_code == 0
    assert result.prompt_records == (
        click.testing.PromptRecord(prompt="Name: ", value="Alice"),
        click.testing.PromptRecord(prompt="Continue? [y/N]: ", value="y"),
    )


def test_r1_confirm_records_raw_entered_value():
    @click.command()
    def cli():
        click.confirm("Proceed?", default=True)

    result = CliRunner(record_prompts=True).invoke(cli, input="n\n")

    assert result.exit_code == 0
    assert result.prompt_records == (
        click.testing.PromptRecord(prompt="Proceed? [Y/n]: ", value="n"),
    )


def test_r1_none_prompt_is_normalized_to_empty_string():
    import click.termui

    @click.command()
    def cli():
        value = click.termui.visible_prompt_func(None)
        click.echo(f"length={len(value)}")

    result = CliRunner(record_prompts=True).invoke(cli, input="abc\n")

    assert result.exit_code == 0
    assert result.prompt_records == (
        click.testing.PromptRecord(prompt="", value="abc"),
    )


@pytest.mark.parametrize("line_ending", ["\n", "\r\n"])
def test_r1_one_trailing_newline_is_removed(line_ending):
    @click.command()
    def cli():
        click.echo(click.prompt("Value"))

    result = CliRunner(record_prompts=True).invoke(
        cli, input=f"secret{line_ending}"
    )

    assert result.exit_code == 0
    assert result.prompt_records == (
        click.testing.PromptRecord(prompt="Value: ", value="secret"),
    )


def test_r1_value_keeps_surrounding_spaces():
    @click.command()
    def cli():
        click.echo(click.prompt("Value"))

    result = CliRunner(record_prompts=True).invoke(cli, input="  padded  \n")

    assert result.exit_code == 0
    assert result.prompt_records == (
        click.testing.PromptRecord(prompt="Value: ", value="  padded  "),
    )


def test_r1_record_prompts_uses_truthiness_and_default_is_disabled():
    @click.command()
    def cli():
        click.prompt("Value")

    runner = CliRunner(record_prompts=1)
    result = runner.invoke(cli, input="x\n")

    assert runner.record_prompts == 1
    assert result.prompt_records == (
        click.testing.PromptRecord(prompt="Value: ", value="x"),
    )

    assert CliRunner(record_prompts=0).invoke(
        cli, input="x\n"
    ).prompt_records == ()
    assert CliRunner(record_prompts=False).invoke(
        cli, input="x\n"
    ).prompt_records == ()
    assert CliRunner().invoke(cli, input="x\n").prompt_records == ()


def test_r2_hidden_prompt_records_hidden_and_hides_input():
    @click.command()
    def cli():
        click.prompt("Secret", hide_input=True)
        click.echo("done")

    result = CliRunner(record_prompts=True).invoke(cli, input="s3cret\n")

    assert result.exit_code == 0
    assert result.prompt_records == (
        click.testing.PromptRecord(
            prompt="Secret: ", value="s3cret", hidden=True
        ),
    )
    assert "s3cret" not in result.output


def test_r2_password_option_records_hidden_prompts():
    @click.command()
    @click.password_option()
    def cli(password):
        click.echo("done")

    result = CliRunner(record_prompts=True).invoke(
        cli, input="hunter2\nhunter2\n"
    )

    assert result.exit_code == 0
    assert result.prompt_records == (
        click.testing.PromptRecord(
            prompt="Password: ", value="hunter2", hidden=True
        ),
        click.testing.PromptRecord(
            prompt="Repeat for confirmation: ",
            value="hunter2",
            hidden=True,
        ),
    )
    assert "hunter2" not in result.output


def test_r3_mixed_prompts_are_recorded_in_call_order():
    @click.command()
    def cli():
        click.prompt("First")
        click.prompt("Second", hide_input=True)
        click.confirm("Third?")
        click.echo("done")

    result = CliRunner(record_prompts=True).invoke(
        cli, input="one\ntwo\ny\n"
    )

    assert result.exit_code == 0
    assert isinstance(result.prompt_records, tuple)
    assert result.prompt_records == (
        click.testing.PromptRecord(prompt="First: ", value="one"),
        click.testing.PromptRecord(
            prompt="Second: ", value="two", hidden=True
        ),
        click.testing.PromptRecord(prompt="Third? [y/N]: ", value="y"),
    )


def test_r3_direct_stdin_read_does_not_create_a_record():
    @click.command()
    def cli():
        raw = sys.stdin.readline().rstrip("\r\n")
        value = click.prompt("Value")
        click.echo(f"{raw}:{value}")

    result = CliRunner(record_prompts=True).invoke(
        cli, input="raw\nprompted\n"
    )

    assert result.exit_code == 0
    assert result.prompt_records == (
        click.testing.PromptRecord(prompt="Value: ", value="prompted"),
    )


def test_r3_prompt_records_are_tuple_and_prompt_record_is_frozen():
    record = click.testing.PromptRecord("Prompt", "value")
    result = Result(
        CliRunner(),
        b"",
        b"",
        b"",
        None,
        0,
        None,
        None,
        prompt_records=[record],
    )

    assert result.prompt_records == (record,)
    assert isinstance(result.prompt_records, tuple)

    with pytest.raises(dataclasses.FrozenInstanceError):
        record.value = "changed"


@pytest.mark.parametrize("hide_input", [False, True])
def test_r4_exhausted_stdin_contributes_no_record(hide_input):
    @click.command()
    def cli():
        click.prompt("Value", hide_input=hide_input)

    result = CliRunner(record_prompts=True).invoke(cli, input="")

    assert result.prompt_records == ()
    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit)
    assert "Aborted!" in result.output


def test_r4_earlier_records_survive_later_exhaustion():
    @click.command()
    def cli():
        click.prompt("First")
        click.prompt("Second")

    result = CliRunner(record_prompts=True).invoke(cli, input="one\n")

    assert result.prompt_records == (
        click.testing.PromptRecord(prompt="First: ", value="one"),
    )
    assert result.exit_code == 1
    assert "Aborted!" in result.output


def test_r5_default_runner_prompt_output_is_unchanged():
    @click.command()
    def cli():
        click.prompt("Name")
        click.confirm("Continue?")
        click.prompt("Password", hide_input=True)
        click.echo("Finished")

    result = CliRunner().invoke(cli, input="Alice\ny\nhunter2\n")

    expected = (
        "Name: Alice\n"
        "Continue? [y/N]: y\n"
        "Password: \n"
        "Finished\n"
    )
    assert result.output == expected
    assert result.stdout == expected
    assert result.stderr == ""
    assert result.exit_code == 0


def test_r5_echo_stdin_still_echoes_stdin():
    @click.command()
    def cli():
        click.echo("start")
        line = sys.stdin.readline()
        click.echo(f"read={line.rstrip()}")

    result = CliRunner(echo_stdin=True).invoke(cli, input="hello\n")

    assert result.output == "start\nhello\nread=hello\n"
    assert result.stdout == "start\nhello\nread=hello\n"
    assert result.stderr == ""
    assert result.exit_code == 0


def test_r6_cli_runner_positional_parameters_keep_their_meaning():
    runner = CliRunner("latin-1", {"R6_ENV": "value"}, True, False, "sys")

    assert runner.charset == "latin-1"
    assert runner.env == {"R6_ENV": "value"}
    assert runner.echo_stdin is True
    assert runner.catch_exceptions is False
    assert runner.capture == "sys"

    @click.command()
    def cli():
        click.echo(os.environ.get("R6_ENV", "missing"))

    result = runner.invoke(cli)
    assert result.output == "value\n"

    @click.command()
    def boom():
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        runner.invoke(boom)


def test_r6_result_positional_arguments_keep_their_meaning():
    runner = CliRunner()
    exc = RuntimeError("boom")
    exc_info = (RuntimeError, exc, None)

    result = Result(
        runner, b"out", b"err", b"outerr", 42, 7, exc, exc_info
    )

    assert result.runner is runner
    assert result.stdout_bytes == b"out"
    assert result.stderr_bytes == b"err"
    assert result.output_bytes == b"outerr"
    assert result.return_value == 42
    assert result.exit_code == 7
    assert result.exception is exc
    assert result.exc_info is exc_info
    assert result.stdout == "out"
    assert result.stderr == "err"
    assert result.output == "outerr"
