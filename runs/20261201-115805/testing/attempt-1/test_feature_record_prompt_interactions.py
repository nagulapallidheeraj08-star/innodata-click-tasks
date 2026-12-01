import dataclasses
import os
import sys

import pytest

import click
import click.testing


def test_r1_visible_prompt_and_confirm_are_recorded():
    @click.command()
    def cli():
        name = click.prompt("Name", prompt_suffix="")
        proceed = click.confirm("Proceed?", prompt_suffix="", show_default=False)
        click.echo(f"{name}:{proceed}")

    runner = click.testing.CliRunner(record_prompts=True)
    assert runner.record_prompts is True
    result = runner.invoke(cli, input="Alice\r\nY\n")

    assert result.exit_code == 0
    assert result.prompt_records == (
        click.testing.PromptRecord("Name", "Alice", False),
        click.testing.PromptRecord("Proceed?", "Y", False),
    )


def test_r1_record_prompts_is_interpreted_by_truthiness():
    @click.command()
    def cli():
        click.prompt("Value", prompt_suffix="")

    result = click.testing.CliRunner(record_prompts=1).invoke(cli, input="x\n")

    assert result.exit_code == 0
    assert result.prompt_records == (
        click.testing.PromptRecord("Value", "x", False),
    )


def test_r2_hidden_prompt_records_value_without_echoing_it():
    @click.command()
    def cli():
        click.prompt("Token", hide_input=True, prompt_suffix="")

    result = click.testing.CliRunner(record_prompts=True).invoke(
        cli, input="s3cret\r\n"
    )

    assert result.exit_code == 0
    assert result.prompt_records == (
        click.testing.PromptRecord("Token", "s3cret", True),
    )
    assert "s3cret" not in result.output
    assert "s3cret" not in result.stdout
    assert "s3cret" not in result.stderr


def test_r2_password_option_records_hidden_prompts():
    @click.command()
    @click.password_option()
    def cli(password):
        click.echo("accepted")

    result = click.testing.CliRunner(record_prompts=True).invoke(
        cli, input="hunter2\nhunter2\n"
    )

    assert result.exit_code == 0
    records = result.prompt_records
    assert len(records) == 2
    assert [record.hidden for record in records] == [True, True]
    assert [record.value for record in records] == ["hunter2", "hunter2"]
    assert records[0].prompt in {"Password", "Password: "}
    assert records[1].prompt in {
        "Repeat for confirmation",
        "Repeat for confirmation: ",
    }
    assert "hunter2" not in result.output


def test_r3_prompt_records_are_ordered_tuple_and_reads_are_ignored():
    @click.command()
    def cli():
        first = click.prompt("Visible", prompt_suffix="")
        second = click.prompt("Hidden", hide_input=True, prompt_suffix="")
        third = click.confirm("Confirm", prompt_suffix="", show_default=False)
        direct = sys.stdin.readline().strip()
        click.echo(f"{first}|{second}|{third}|{direct}")

    result = click.testing.CliRunner(record_prompts=True).invoke(
        cli, input="one\ntwo\ny\nleftover\n"
    )

    assert result.exit_code == 0
    assert isinstance(result.prompt_records, tuple)
    assert result.prompt_records == (
        click.testing.PromptRecord("Visible", "one", False),
        click.testing.PromptRecord("Hidden", "two", True),
        click.testing.PromptRecord("Confirm", "y", False),
    )
    assert result.output.endswith("one|two|True|leftover\n")


def test_r3_direct_stdin_read_does_not_create_prompt_record():
    @click.command()
    def cli():
        click.echo(sys.stdin.read())

    result = click.testing.CliRunner(record_prompts=True).invoke(
        cli, input="raw input\n"
    )

    assert result.exit_code == 0
    assert result.prompt_records == ()
    assert result.output == "raw input\n"


def test_r3_prompt_record_is_frozen():
    record = click.testing.PromptRecord("Prompt", "value")

    assert record.hidden is False

    with pytest.raises(dataclasses.FrozenInstanceError):
        record.prompt = "changed"


def test_r3_result_stores_prompt_records_as_tuple():
    runner = click.testing.CliRunner()
    record = click.testing.PromptRecord("Prompt", "value")

    result = click.testing.Result(
        runner,
        b"",
        b"",
        b"",
        None,
        0,
        None,
        None,
        prompt_records=[record],
    )
    empty = click.testing.Result(runner, b"", b"", b"", None, 0, None)

    assert result.prompt_records == (record,)
    assert isinstance(result.prompt_records, tuple)
    assert empty.prompt_records == ()


@pytest.mark.parametrize("hide_input", [False, True])
def test_r4_exhausted_prompt_contributes_no_record(hide_input):
    @click.command()
    def cli():
        click.prompt("Value", hide_input=hide_input, prompt_suffix="")

    baseline = click.testing.CliRunner().invoke(cli, input="")
    result = click.testing.CliRunner(record_prompts=True).invoke(cli, input="")

    assert result.prompt_records == ()
    assert result.exit_code == baseline.exit_code
    assert result.exit_code == 1
    assert result.output == baseline.output
    assert result.stdout == baseline.stdout
    assert result.stderr == baseline.stderr
    assert type(result.exception) is type(baseline.exception)


@pytest.mark.parametrize("hide_second", [False, True])
def test_r4_exhaustion_keeps_only_completed_prompt_record(hide_second):
    @click.command()
    def cli():
        click.prompt("First", prompt_suffix="")
        click.prompt("Second", hide_input=hide_second, prompt_suffix="")

    result = click.testing.CliRunner(record_prompts=True).invoke(
        cli, input="one\n"
    )

    assert result.exit_code == 1
    assert result.prompt_records == (
        click.testing.PromptRecord("First", "one", False),
    )


def test_r5_default_runner_prompt_output_is_unchanged():
    @click.command()
    def cli():
        name = click.prompt("Name", prompt_suffix="")
        confirmed = click.confirm("Continue?", prompt_suffix="", show_default=False)
        secret = click.prompt("Secret", hide_input=True, prompt_suffix="")
        click.echo(f"{name}|{confirmed}")

    result = click.testing.CliRunner().invoke(
        cli, input="Alice\nY\ns3cret\n"
    )

    expected = "NameAlice\nContinue?Y\nSecret\nAlice|True\n"
    assert result.output == expected
    assert result.stdout == expected
    assert result.stderr == ""
    assert result.exit_code == 0


def test_r5_echo_stdin_output_is_unchanged():
    @click.command()
    def cli():
        data = sys.stdin.read()
        click.echo(repr(data))

    result = click.testing.CliRunner(echo_stdin=True).invoke(
        cli, input="plain\n"
    )

    assert result.output == "plain\n'plain\\n'\n"
    assert result.stdout == "plain\n'plain\\n'\n"
    assert result.stderr == ""
    assert result.exit_code == 0


def test_r6_cli_runner_positional_parameters_keep_their_meanings():
    runner = click.testing.CliRunner(
        "utf-8", {"CLICK_R6_ENV": "runner-value"}, True, False, "sys"
    )

    assert runner.charset == "utf-8"
    assert dict(runner.env) == {"CLICK_R6_ENV": "runner-value"}
    assert runner.echo_stdin is True
    assert runner.catch_exceptions is False
    assert runner.capture == "sys"

    @click.command()
    def show_env():
        click.echo(os.environ.get("CLICK_R6_ENV", "missing"))

    result = runner.invoke(show_env, input="")
    assert result.exit_code == 0
    assert result.output == "runner-value\n"

    @click.command()
    def boom():
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        runner.invoke(boom)


def test_r6_result_positional_arguments_through_exc_info_keep_their_meanings():
    runner = click.testing.CliRunner()

    try:
        raise RuntimeError("boom")
    except RuntimeError:
        exc_info = sys.exc_info()

    result = click.testing.Result(
        runner,
        b"stdout",
        b"stderr",
        b"stdoutstderr",
        42,
        7,
        exc_info[1],
        exc_info,
    )

    assert result.runner is runner
    assert result.stdout_bytes == b"stdout"
    assert result.stderr_bytes == b"stderr"
    assert result.output_bytes == b"stdoutstderr"
    assert result.return_value == 42
    assert result.exit_code == 7
    assert result.exception is exc_info[1]
    assert result.exc_info is exc_info
    assert result.stdout == "stdout"
    assert result.stderr == "stderr"
    assert result.output == "stdoutstderr"
