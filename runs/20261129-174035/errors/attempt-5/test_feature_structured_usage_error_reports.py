import difflib
import io
import json

import click


KEYS = {
    "error",
    "message",
    "exit_code",
    "command_path",
    "usage",
    "help_option",
    "param_hint",
    "param_type",
    "possibilities",
    "option_name",
    "command_name",
}


def _msg(base, possibilities):
    if not possibilities:
        return base

    joined = ", ".join(repr(p) for p in sorted(possibilities))

    if len(possibilities) == 1:
        return f"{base} Did you mean {joined}?"

    return f"{base} (Did you mean one of: {joined}?)"


def _none(data, *keys):
    for key in keys:
        assert data[key] is None


def test_r1_to_dict_common_fields():
    ctx = click.Context(
        click.Command("cli"), help_option_names=["-h", "--help", "--assist"]
    )
    err = click.UsageError("bad", ctx)
    data = err.to_dict()

    assert set(data) == KEYS
    assert len(data) == 11
    assert data["error"] == "usage_error"
    assert data["message"] == err.format_message() == "bad"
    assert data["exit_code"] == 2
    assert data["command_path"] == ctx.command_path
    assert data["usage"] == ctx.get_usage()
    assert data["help_option"] == max(
        ctx.command.get_help_option_names(ctx), key=len
    )
    assert data["help_option"] == "--assist"
    _none(
        data,
        "param_hint",
        "param_type",
        "possibilities",
        "option_name",
        "command_name",
    )

    ctx = click.Context(click.Command("cli", add_help_option=False))
    data = click.UsageError("bad", ctx).to_dict()
    assert data["help_option"] is None
    assert data["command_path"] == ctx.command_path
    assert data["usage"] == ctx.get_usage()

    data = click.UsageError("bad").to_dict()
    assert data["command_path"] is None
    assert data["usage"] is None
    assert data["help_option"] is None


def test_r2_error_codes_and_specific_fields():
    from click.exceptions import NoArgsIsHelpError

    ctx = click.Context(click.Command("cli"))
    cases = [
        (click.UsageError("bad", ctx), "usage_error"),
        (click.BadParameter("bad", ctx), "bad_parameter"),
        (click.MissingParameter(ctx=ctx), "missing_parameter"),
        (click.NoSuchOption("--foo", ctx=ctx), "no_such_option"),
        (click.NoSuchCommand("foo", ctx=ctx), "no_such_command"),
        (click.BadOptionUsage("--foo", "bad", ctx), "bad_option_usage"),
        (click.BadArgumentUsage("bad", ctx), "bad_argument_usage"),
        (NoArgsIsHelpError(ctx), "no_args_is_help"),
    ]

    for err, code in cases:
        assert type(err).error_code == code
        assert err.error_code == code
        data = err.to_dict()
        assert set(data) == KEYS
        assert data["error"] == code

    err = click.BadParameter("bad", ctx=ctx, param_hint="--foo")
    assert err.to_dict()["param_hint"] == "--foo"
    assert err.format_message() == "Invalid value for --foo: bad"

    err = click.BadParameter("bad", ctx=ctx, param_hint=["--foo", "-f"])
    assert err.to_dict()["param_hint"] == "'--foo' / '-f'"
    assert err.format_message() == "Invalid value for '--foo' / '-f': bad"

    opt = click.Option(["--foo"])
    err = click.BadParameter("bad", ctx=ctx, param=opt)
    hint = opt.get_error_hint(ctx)
    assert err.to_dict()["param_hint"] == hint
    assert err.format_message() == f"Invalid value for {hint}: bad"

    err = click.BadParameter("bad", ctx=ctx)
    assert err.to_dict()["param_hint"] is None
    assert err.format_message() == "Invalid value: bad"

    arg = click.Argument(["bar"])
    assert click.MissingParameter("msg", ctx=ctx, param=opt).to_dict()[
        "param_type"
    ] == "option"
    assert click.MissingParameter("msg", ctx=ctx, param=arg).to_dict()[
        "param_type"
    ] == "argument"
    assert click.MissingParameter(
        "msg", ctx=ctx, param=opt, param_type="parameter"
    ).to_dict()["param_type"] == "parameter"
    assert click.MissingParameter("msg", ctx=ctx).to_dict()["param_type"] is None


def test_r3_subclass_specific_fields():
    from click.exceptions import NoArgsIsHelpError

    ctx = click.Context(click.Command("cli"))

    err = click.NoSuchOption("--zzzz", ctx=ctx)
    data = err.to_dict()
    assert data["option_name"] == "--zzzz"
    assert data["possibilities"] is None
    _none(data, "param_hint", "param_type", "command_name")

    err = click.NoSuchOption(
        "--fooo", possibilities=["--foo", "--bar", "--baz"], ctx=ctx
    )
    assert err.possibilities
    data = err.to_dict()
    assert data["option_name"] == "--fooo"
    assert data["possibilities"] == err.possibilities
    assert data["possibilities"] is not err.possibilities
    _none(data, "param_hint", "param_type", "command_name")

    err = click.NoSuchOption("--zzzz", possibilities=["--foo"], ctx=ctx)
    assert err.possibilities == []
    data = err.to_dict()
    assert data["possibilities"] == []
    assert data["possibilities"] is not err.possibilities

    err = click.NoSuchCommand("zzzz", ctx=ctx)
    data = err.to_dict()
    assert data["command_name"] == "zzzz"
    assert data["possibilities"] is None
    _none(data, "param_hint", "param_type", "option_name")

    err = click.NoSuchCommand(
        "runn", possibilities=["run", "runs", "start"], ctx=ctx
    )
    assert err.possibilities
    data = err.to_dict()
    assert data["command_name"] == "runn"
    assert data["possibilities"] == err.possibilities
    assert data["possibilities"] is not err.possibilities
    _none(data, "param_hint", "param_type", "option_name")

    err = click.NoSuchCommand("zzzz", possibilities=["run"], ctx=ctx)
    assert err.possibilities == []
    data = err.to_dict()
    assert data["possibilities"] == []
    assert data["possibilities"] is not err.possibilities

    data = click.BadOptionUsage("--foo", "bad", ctx).to_dict()
    assert data["option_name"] == "--foo"
    _none(data, "param_hint", "param_type", "possibilities", "command_name")

    for err in (click.BadArgumentUsage("bad", ctx), NoArgsIsHelpError(ctx)):
        data = err.to_dict()
        _none(
            data,
            "param_hint",
            "param_type",
            "possibilities",
            "option_name",
            "command_name",
        )


def test_r4_show_json_file_and_stderr(capsys):
    ctx = click.Context(click.Command("cli"))
    err = click.UsageError("bad", ctx)
    expected = json.dumps(err.to_dict(), sort_keys=True) + "\n"

    buf = io.StringIO()
    err.show_json(file=buf)
    out = buf.getvalue()

    assert out == expected
    assert out.endswith("\n")
    assert out.count("\n") == 1
    assert json.loads(out[:-1]) == err.to_dict()
    assert "Error: " not in out
    assert "Try " not in out
    assert "\x1b" not in out
    assert not out.startswith("Usage:")

    err.show_json()
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == expected
    assert "\x1b" not in captured.err


def test_r5_show_and_clirunner_unchanged():
    from click.testing import CliRunner

    ctx = click.Context(
        click.Command("cli"), help_option_names=["-h", "--help", "--assist"]
    )
    err = click.UsageError("bad", ctx)
    buf = io.StringIO()
    err.show(file=buf)
    out = buf.getvalue()
    usage = ctx.get_usage()
    hint = "Try 'cli --assist' for help."
    message = f"Error: {err.format_message()}"

    assert out.startswith(usage)
    assert hint in out
    assert message in out
    assert out.index(usage) < out.index(hint) < out.index(message)
    assert '"error":' not in out

    ctx = click.Context(click.Command("cli", add_help_option=False))
    err = click.UsageError("bad", ctx)
    buf = io.StringIO()
    err.show(file=buf)
    out = buf.getvalue()
    assert out.startswith(ctx.get_usage())
    assert "Try " not in out
    assert out.rstrip("\n").endswith(f"Error: {err.format_message()}")

    @click.command()
    def cli():
        raise click.UsageError("bad", click.get_current_context())

    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 2
    stderr = result.stderr
    assert "Usage: cli" in stderr
    assert "Try 'cli --help' for help." in stderr
    assert "Error: bad" in stderr
    assert (
        stderr.index("Usage: cli")
        < stderr.index("Try 'cli --help' for help.")
        < stderr.index("Error: bad")
    )
    assert '"error":' not in stderr


def test_r6_existing_behavior_unchanged():
    ctx = click.Context(click.Command("cli"))
    opt = click.Option(["--foo"])

    assert click.UsageError("bad", ctx).format_message() == "bad"
    assert click.BadParameter("bad", ctx).format_message() == "Invalid value: bad"
    assert (
        click.BadParameter("bad", ctx, param_hint="--foo").format_message()
        == "Invalid value for --foo: bad"
    )
    assert (
        click.BadParameter("bad", ctx, param_hint=["--foo", "-f"]).format_message()
        == "Invalid value for '--foo' / '-f': bad"
    )

    hint = opt.get_error_hint(ctx)
    assert (
        click.BadParameter("bad", ctx, param=opt).format_message()
        == f"Invalid value for {hint}: bad"
    )

    missing = click.MissingParameter("required", ctx=ctx, param=opt)
    assert missing.param_type is None
    assert missing.format_message() == "Missing option '--foo'. required"

    missing = click.MissingParameter(
        "required", ctx=ctx, param=opt, param_type="parameter"
    )
    assert missing.param_type == "parameter"
    assert missing.format_message() == "Missing parameter '--foo'. required"

    choices = ["--foo", "--bar", "--baz"]
    err = click.NoSuchOption("--fooo", possibilities=choices, ctx=ctx)
    expected = difflib.get_close_matches("--fooo", choices)
    assert err.option_name == "--fooo"
    assert err.possibilities == expected
    assert err.format_message() == _msg("No such option '--fooo'.", expected)

    err = click.NoSuchOption("--zzzz", ctx=ctx)
    assert err.possibilities is None
    assert err.format_message() == "No such option '--zzzz'."

    choices = ["run", "runs", "start"]
    err = click.NoSuchCommand("runn", possibilities=choices, ctx=ctx)
    expected = difflib.get_close_matches("runn", choices)
    assert err.command_name == "runn"
    assert err.possibilities == expected
    assert err.format_message() == _msg("No such command 'runn'.", expected)

    err = click.NoSuchCommand("zzzz", ctx=ctx)
    assert err.possibilities is None
    assert err.format_message() == "No such command 'zzzz'."

    err = click.BadOptionUsage("--foo", "bad", ctx)
    assert err.option_name == "--foo"
    assert err.format_message() == "bad"
