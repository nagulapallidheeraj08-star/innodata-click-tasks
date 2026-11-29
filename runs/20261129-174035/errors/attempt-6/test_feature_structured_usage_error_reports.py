import difflib
import io
import json

import click
from click.testing import CliRunner

KEYS = {
    "error", "message", "exit_code", "command_path", "usage",
    "help_option", "param_hint", "param_type", "possibilities",
    "option_name", "command_name",
}


def mk_ctx(command=None, help_option_names=None, info_name="cli"):
    if command is None:
        command = click.Command("cli")
    return click.Context(
        command, info_name=info_name, help_option_names=help_option_names
    )


# ---------------------------------------------------------------- R1

def test_r1_plain_usage_error_to_dict_has_exact_keys_and_common_values():
    ctx = mk_ctx(help_option_names=["-h", "--help"])
    err = click.UsageError("bad", ctx)
    data = err.to_dict()

    assert set(data) == KEYS
    assert len(data) == 11
    assert data["error"] == "usage_error"
    assert data["message"] == err.format_message() == "bad"
    assert data["exit_code"] == 2
    assert data["command_path"] == ctx.command_path == "cli"
    assert data["usage"] == ctx.get_usage()
    assert data["help_option"] == "--help"
    assert data["help_option"] == max(
        ctx.command.get_help_option_names(ctx), key=len
    )
    for key in ("param_hint", "param_type", "possibilities",
                "option_name", "command_name"):
        assert data[key] is None


def test_r1_help_option_none_when_command_has_no_help_option():
    cmd = click.Command("cli", add_help_option=False)
    err = click.UsageError("bad", mk_ctx(command=cmd))
    assert err.to_dict()["help_option"] is None


def test_r1_help_option_none_when_help_names_empty():
    err = click.UsageError("bad", mk_ctx(help_option_names=[]))
    assert err.to_dict()["help_option"] is None


# ---------------------------------------------------------------- R2

def test_r2_usage_error_error_code():
    assert click.UsageError.error_code == "usage_error"
    assert click.UsageError("bad").error_code == "usage_error"


def test_r2_subclass_error_codes():
    ctx = mk_ctx()
    cases = [
        (click.BadParameter("bad", ctx), "bad_parameter"),
        (click.MissingParameter("bad", ctx), "missing_parameter"),
        (click.NoSuchOption("--bad"), "no_such_option"),
        (click.NoSuchCommand("bad"), "no_such_command"),
        (click.BadOptionUsage("--bad", "bad"), "bad_option_usage"),
        (click.BadArgumentUsage("bad"), "bad_argument_usage"),
        (click.NoArgsIsHelpError(ctx), "no_args_is_help"),
    ]
    for err, code in cases:
        assert err.error_code == code


def test_r2_bad_parameter_param_hint_string():
    ctx = mk_ctx()
    err = click.BadParameter("bad", ctx, param_hint="--foo")
    data = err.to_dict()
    assert set(data) == KEYS
    assert data["param_hint"] == "--foo"
    assert err.format_message() == "Invalid value for --foo: bad"
    for key in ("param_type", "possibilities", "option_name", "command_name"):
        assert data[key] is None


def test_r2_bad_parameter_param_hint_sequence_is_joined():
    err = click.BadParameter("bad", mk_ctx(), param_hint=["--foo", "--bar"])
    assert err.to_dict()["param_hint"] == "'--foo' / '--bar'"
    assert err.format_message() == "Invalid value for '--foo' / '--bar': bad"


def test_r2_bad_parameter_param_hint_from_param():
    ctx = mk_ctx()
    opt = click.Option(["--foo"])
    err = click.BadParameter("bad", ctx, param=opt)
    assert err.to_dict()["param_hint"] == opt.get_error_hint(ctx) == "'--foo'"
    assert err.format_message() == "Invalid value for '--foo': bad"


def test_r2_bad_parameter_param_hint_none():
    err = click.BadParameter("bad", mk_ctx())
    assert err.to_dict()["param_hint"] is None
    assert err.format_message() == "Invalid value: bad"


def test_r2_missing_parameter_param_type_explicit():
    err = click.MissingParameter("need", mk_ctx(), param_type="argument")
    assert err.to_dict()["param_type"] == "argument"
    assert err.to_dict()["error"] == "missing_parameter"


def test_r2_missing_parameter_param_type_from_option():
    opt = click.Option(["--foo"])
    err = click.MissingParameter("need", mk_ctx(), param=opt)
    assert opt.param_type_name == "option"
    assert err.to_dict()["param_type"] == "option"


def test_r2_missing_parameter_param_type_from_argument():
    arg = click.Argument(["src"])
    err = click.MissingParameter("need", mk_ctx(), param=arg)
    assert err.to_dict()["param_type"] == "argument"


def test_r2_missing_parameter_param_type_none():
    err = click.MissingParameter("need", mk_ctx())
    assert err.to_dict()["param_type"] is None


def test_r2_missing_parameter_explicit_param_type_wins():
    opt = click.Option(["--foo"])
    err = click.MissingParameter("need", mk_ctx(), param=opt,
                                 param_type="argument")
    assert err.to_dict()["param_type"] == "argument"


# ---------------------------------------------------------------- R3

def test_r3_no_such_option_name_and_new_possibilities_list():
    err = click.NoSuchOption("--fooo", possibilities=["--foo", "--bar"])
    data = err.to_dict()
    assert set(data) == KEYS
    assert data["error"] == "no_such_option"
    assert data["option_name"] == "--fooo"
    assert err.possibilities == ["--foo"]
    assert data["possibilities"] == err.possibilities
    assert data["possibilities"] is not err.possibilities
    for key in ("param_hint", "param_type", "command_name"):
        assert data[key] is None


def test_r3_no_such_option_empty_match_list_is_new_list():
    err = click.NoSuchOption("zzz", possibilities=["--foo"])
    assert err.possibilities == []
    data = err.to_dict()
    assert data["possibilities"] == []
    assert data["possibilities"] is not err.possibilities


def test_r3_no_such_option_possibilities_none():
    err = click.NoSuchOption("--fooo")
    assert err.possibilities is None
    assert err.to_dict()["possibilities"] is None
    assert err.to_dict()["option_name"] == "--fooo"


def test_r3_no_such_command_name_and_new_possibilities_list():
    err = click.NoSuchCommand("puss", possibilities=["push"])
    data = err.to_dict()
    assert set(data) == KEYS
    assert data["error"] == "no_such_command"
    assert data["command_name"] == "puss"
    assert err.possibilities == ["push"]
    assert data["possibilities"] == ["push"]
    assert data["possibilities"] is not err.possibilities
    for key in ("param_hint", "param_type", "option_name"):
        assert data[key] is None


def test_r3_no_such_command_possibilities_none():
    err = click.NoSuchCommand("puss")
    assert err.possibilities is None
    assert err.to_dict()["possibilities"] is None
    assert err.to_dict()["command_name"] == "puss"


def test_r3_bad_option_usage_reports_option_name_only():
    err = click.BadOptionUsage("--foo", "bad")
    data = err.to_dict()
    assert set(data) == KEYS
    assert data["error"] == "bad_option_usage"
    assert data["option_name"] == "--foo"
    for key in ("param_hint", "param_type", "possibilities", "command_name"):
        assert data[key] is None


# ---------------------------------------------------------------- R4

def test_r4_show_json_writes_one_line_to_file():
    ctx = mk_ctx(help_option_names=["-h", "--help"])
    err = click.UsageError("bad", ctx)
    buf = io.StringIO()
    err.show_json(file=buf)
    out = buf.getvalue()
    assert out == json.dumps(err.to_dict(), sort_keys=True) + "\n"
    assert out.count("\n") == 1
    assert json.loads(out) == err.to_dict()
    assert "Usage:" not in out
    assert "Try '" not in out
    assert "Error: " not in out
    assert "\x1b" not in out


def test_r4_show_json_defaults_to_stderr(capsys):
    err = click.UsageError("bad", mk_ctx())
    err.show_json()
    out = capsys.readouterr().err
    assert out == json.dumps(err.to_dict(), sort_keys=True) + "\n"
    assert out.count("\n") == 1
    assert json.loads(out) == err.to_dict()
    assert "\x1b" not in out


def test_r4_show_json_no_ansi_with_colored_context():
    ctx = mk_ctx()
    ctx.color = True
    err = click.UsageError("bad", ctx)
    buf = io.StringIO()
    err.show_json(file=buf)
    assert "\x1b" not in buf.getvalue()


def test_r4_show_json_uses_subclass_to_dict():
    err = click.NoSuchOption("--fooo", possibilities=["--foo"])
    buf = io.StringIO()
    err.show_json(file=buf)
    out = buf.getvalue()
    data = json.loads(out)
    assert data == err.to_dict()
    assert data["error"] == "no_such_option"
    assert data["option_name"] == "--fooo"
    assert data["possibilities"] == ["--foo"]
    assert out == json.dumps(err.to_dict(), sort_keys=True) + "\n"


# ---------------------------------------------------------------- R5

def test_r5_show_prints_usage_hint_then_error():
    ctx = mk_ctx(help_option_names=["-h", "--assist"])
    err = click.UsageError("bad", ctx)
    buf = io.StringIO()
    err.show(file=buf)
    option = max(ctx.command.get_help_option_names(ctx), key=len)
    expected = (
        f"{ctx.get_usage()}\n"
        f"Try '{ctx.command_path} {option}' for help.\n"
        "\n"
        "Error: bad\n"
    )
    assert buf.getvalue() == expected
    assert "{" not in buf.getvalue()
    assert "error_code" not in buf.getvalue()


def test_r5_show_without_help_option_omits_hint():
    cmd = click.Command("cli", add_help_option=False)
    ctx = mk_ctx(command=cmd)
    err = click.UsageError("bad", ctx)
    buf = io.StringIO()
    err.show(file=buf)
    assert buf.getvalue() == f"{ctx.get_usage()}\n\nError: bad\n"


def test_r5_clirunner_usage_error_stderr_unchanged():
    @click.command(context_settings={"help_option_names": ["-h", "--assist"]})
    def cli():
        raise click.UsageError("bad")

    result = CliRunner().invoke(cli, [], prog_name="cli")
    expected = (
        "Usage: cli [OPTIONS]\n"
        "Try 'cli --assist' for help.\n"
        "\n"
        "Error: bad\n"
    )
    assert result.exit_code == 2
    assert result.stderr == expected


# ---------------------------------------------------------------- R6

def test_r6_usage_error_format_message_and_attributes_unchanged():
    ctx = mk_ctx()
    err = click.UsageError("bad", ctx)
    assert err.format_message() == "bad"
    assert err.exit_code == 2
    assert err.ctx is ctx
    assert err.cmd is ctx.command


def test_r6_bad_parameter_format_message_unchanged():
    ctx = mk_ctx()
    assert click.BadParameter("bad", ctx).format_message() == "Invalid value: bad"
    assert (
        click.BadParameter("bad", ctx, param_hint="--foo").format_message()
        == "Invalid value for --foo: bad"
    )
    assert (
        click.BadParameter("bad", ctx,
                           param_hint=["--foo", "--bar"]).format_message()
        == "Invalid value for '--foo' / '--bar': bad"
    )
    opt = click.Option(["--foo"])
    err = click.BadParameter("bad", ctx, param=opt)
    assert err.format_message() == f"Invalid value for {opt.get_error_hint(ctx)}: bad"


def test_r6_missing_parameter_format_message_and_attribute_unchanged():
    ctx = mk_ctx()
    err = click.MissingParameter("need", ctx, param_type="option")
    assert err.param_type == "option"
    assert err.format_message() == "Missing option. need"

    opt = click.Option(["--foo"])
    err2 = click.MissingParameter("need", ctx, param=opt)
    assert err2.param_type is None
    assert err2.format_message() == "Missing option '--foo'. need"


def test_r6_suggestion_values_and_format_message_unchanged():
    names = ["--foo", "--fob", "--bar"]
    expected = difflib.get_close_matches("--fo", names)
    err = click.NoSuchOption("--fo", possibilities=names)
    assert err.option_name == "--fo"
    assert err.possibilities == expected
    assert len(expected) == 2
    joined = ", ".join(repr(p) for p in sorted(expected))
    assert err.format_message() == (
        f"No such option '--fo'. (Did you mean one of: {joined}?)"
    )


def test_r6_no_such_command_suggestions_unchanged():
    names = ["push", "pull", "fetch"]
    expected = difflib.get_close_matches("puss", names)
    err = click.NoSuchCommand("puss", possibilities=names)
    assert err.command_name == "puss"
    assert err.possibilities == expected == ["push"]
    assert err.format_message() == (
        "No such command 'puss'. Did you mean 'push'?"
    )


def test_r6_no_suggestions_when_possibilities_none_or_empty():
    assert click.NoSuchOption("--foo").possibilities is None
    assert click.NoSuchOption("--foo", possibilities=[]).possibilities is None
    assert click.NoSuchCommand("foo").possibilities is None
    assert click.NoSuchCommand("foo", possibilities=[]).possibilities is None


def test_r6_option_command_and_param_attributes_unchanged():
    assert click.BadOptionUsage("--foo", "bad").option_name == "--foo"
    assert click.NoSuchOption("--foo").option_name == "--foo"
    assert click.NoSuchCommand("foo").command_name == "foo"
    err = click.BadParameter("bad", param_hint=["--foo", "--bar"])
    assert err.param_hint == ["--foo", "--bar"]


def test_r6_no_args_is_help_format_message_unchanged():
    ctx = mk_ctx()
    err = click.NoArgsIsHelpError(ctx)
    assert err.format_message() == ctx.get_help()
    assert err.exit_code == 2
