import difflib
import io
import json

import click
from click.testing import CliRunner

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
SPEC = (
    "param_hint",
    "param_type",
    "possibilities",
    "option_name",
    "command_name",
)


def _ctx(names=None):
    if names is None:
        names = ["--help"]
    cmd = click.Command("cmd")
    return cmd, click.Context(cmd, info_name="cmd", help_option_names=list(names))


def test_r1_to_dict_plain_usage_error():
    cmd, ctx = _ctx(["-h", "--help", "--assist"])
    e = click.UsageError("bad", ctx)
    d = e.to_dict()
    assert set(d) == KEYS
    assert len(d) == 11
    assert d["error"] == "usage_error"
    assert d["message"] == e.format_message() == "bad"
    assert d["exit_code"] == 2
    assert d["command_path"] == ctx.command_path
    assert d["usage"] == ctx.get_usage()
    names = cmd.get_help_option_names(ctx)
    assert d["help_option"] == max(names, key=len) == "--assist"
    for key in SPEC:
        assert d[key] is None

    cmd2, ctx2 = _ctx([])
    assert cmd2.get_help_option(ctx2) is None
    d2 = click.UsageError("bad", ctx2).to_dict()
    assert d2["help_option"] is None
    assert d2["command_path"] == ctx2.command_path
    assert d2["usage"] == ctx2.get_usage()

    d3 = click.UsageError("bad").to_dict()
    assert set(d3) == KEYS
    assert d3["command_path"] is None
    assert d3["usage"] is None
    assert d3["help_option"] is None
    for key in SPEC:
        assert d3[key] is None


def test_r2_error_codes():
    _, ctx = _ctx()
    cases = [
        (click.BadParameter("bad", ctx), "bad_parameter"),
        (click.MissingParameter(ctx=ctx), "missing_parameter"),
        (click.NoSuchOption("--foo", ctx=ctx), "no_such_option"),
        (click.NoSuchCommand("foo", ctx=ctx), "no_such_command"),
        (click.BadOptionUsage("--foo", "bad", ctx), "bad_option_usage"),
        (click.BadArgumentUsage("bad", ctx), "bad_argument_usage"),
        (click.NoArgsIsHelpError(ctx), "no_args_is_help"),
    ]
    assert click.UsageError.error_code == "usage_error"
    for e, code in cases:
        assert e.error_code == code
        d = e.to_dict()
        assert set(d) == KEYS
        assert d["error"] == code


def test_r2_bad_parameter_hint():
    _, ctx = _ctx()
    assert click.BadParameter("bad", ctx, param_hint="--foo").to_dict()["param_hint"] == "--foo"
    assert click.BadParameter("bad", ctx, param_hint=["--foo", "--bar"]).to_dict()["param_hint"] == "'--foo' / '--bar'"
    p = click.Option(["--foo"])
    e = click.BadParameter("bad", ctx, param=p)
    assert e.to_dict()["param_hint"] == p.get_error_hint(ctx) == "'--foo'"
    assert click.BadParameter("bad", ctx).to_dict()["param_hint"] is None
    assert click.BadParameter("bad", ctx, param=p, param_hint="--override").to_dict()["param_hint"] == "--override"


def test_r2_missing_parameter_param_type():
    _, ctx = _ctx()
    o = click.Option(["--foo"])
    a = click.Argument(["name"])
    assert click.MissingParameter(ctx=ctx, param_type="parameter").to_dict()["param_type"] == "parameter"
    assert click.MissingParameter(ctx=ctx, param=o).to_dict()["param_type"] == o.param_type_name == "option"
    assert click.MissingParameter(ctx=ctx, param=a).to_dict()["param_type"] == a.param_type_name == "argument"
    assert click.MissingParameter(ctx=ctx).to_dict()["param_type"] is None
    assert click.MissingParameter(ctx=ctx, param=o, param_type="argument").to_dict()["param_type"] == "argument"


def test_r3_no_such_option():
    _, ctx = _ctx()
    e = click.NoSuchOption("--foobar", possibilities=["--foobaz", "--spam"], ctx=ctx)
    assert e.possibilities == ["--foobaz"]
    d = e.to_dict()
    assert d["option_name"] == "--foobar"
    assert d["possibilities"] == e.possibilities
    assert d["possibilities"] is not e.possibilities
    for key in ("param_hint", "param_type", "command_name"):
        assert d[key] is None
    e2 = click.NoSuchOption("--zzzz", ctx=ctx)
    assert e2.possibilities is None
    assert e2.to_dict()["possibilities"] is None
    e3 = click.NoSuchOption("--zzzz", possibilities=["--aaaa"], ctx=ctx)
    assert e3.possibilities is None
    assert e3.to_dict()["possibilities"] is None


def test_r3_no_such_command():
    _, ctx = _ctx()
    e = click.NoSuchCommand("foobar", possibilities=["foobaz", "spam"], ctx=ctx)
    assert e.possibilities == ["foobaz"]
    d = e.to_dict()
    assert d["command_name"] == "foobar"
    assert d["possibilities"] == e.possibilities
    assert d["possibilities"] is not e.possibilities
    for key in ("param_hint", "param_type", "option_name"):
        assert d[key] is None
    e2 = click.NoSuchCommand("zzzz", ctx=ctx)
    assert e2.possibilities is None
    assert e2.to_dict()["possibilities"] is None


def test_r3_bad_option_usage():
    _, ctx = _ctx()
    d = click.BadOptionUsage("--foo", "bad", ctx).to_dict()
    assert d["option_name"] == "--foo"
    for key in ("param_hint", "param_type", "possibilities", "command_name"):
        assert d[key] is None


def test_r3_bad_argument_and_no_args_specific_fields():
    _, ctx = _ctx()
    for e in (click.BadArgumentUsage("bad", ctx), click.NoArgsIsHelpError(ctx)):
        d = e.to_dict()
        for key in SPEC:
            assert d[key] is None


def test_r4_show_json_file():
    _, ctx = _ctx(["-h", "--help"])
    e = click.NoSuchOption("--foobar", possibilities=["--foobaz"], ctx=ctx)
    f = io.StringIO()
    e.show_json(file=f)
    out = f.getvalue()
    assert out.endswith("\n")
    assert out.count("\n") == 1
    assert json.loads(out) == e.to_dict()
    assert out == json.dumps(e.to_dict(), sort_keys=True) + "\n"
    assert not out.startswith("Usage:")
    assert "Try '" not in out
    assert "Error: " not in out
    assert "\x1b" not in out


def test_r4_show_json_stderr(capsys):
    _, ctx = _ctx()
    e = click.UsageError("bad", ctx)
    e.show_json()
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == json.dumps(e.to_dict(), sort_keys=True) + "\n"
    assert captured.err.count("\n") == 1
    assert json.loads(captured.err) == e.to_dict()
    assert not captured.err.startswith("Usage:")
    assert "Try '" not in captured.err
    assert "Error: " not in captured.err
    assert "\x1b" not in captured.err


def test_r5_show_order_with_help():
    _, ctx = _ctx(["-h", "--help"])
    e = click.UsageError("bad", ctx)
    f = io.StringIO()
    e.show(file=f)
    out = f.getvalue()
    assert out == f"{ctx.get_usage()}\nTry 'cmd --help' for help.\n\nError: bad\n"
    assert out.index("Usage:") < out.index("Try '") < out.index("Error: bad")
    assert "{" not in out
    assert "error_code" not in out


def test_r5_show_without_help():
    _, ctx = _ctx([])
    e = click.UsageError("bad", ctx)
    f = io.StringIO()
    e.show(file=f)
    out = f.getvalue()
    assert out == f"{ctx.get_usage()}\n\nError: bad\n"
    assert "Try '" not in out
    assert out.index(ctx.get_usage()) < out.index("Error: bad")
    assert "{" not in out


def test_r5_cli_runner_stderr_unchanged():
    @click.command()
    @click.pass_context
    def cli(ctx):
        raise click.UsageError("boom", ctx)

    result = CliRunner().invoke(cli)
    assert result.exit_code == 2
    assert result.stderr == (
        "Usage: cli [OPTIONS]\n"
        "Try 'cli --help' for help.\n"
        "\n"
        "Error: boom\n"
    )
    assert "{" not in result.stderr


def test_r6_usage_and_bad_parameter_format_message():
    cmd, ctx = _ctx()
    e = click.UsageError("bad", ctx)
    assert e.format_message() == "bad"
    assert e.message == "bad"
    assert e.exit_code == 2
    assert e.ctx is ctx
    assert e.cmd is cmd
    assert click.BadParameter("bad", ctx).format_message() == "Invalid value: bad"
    assert click.BadParameter("bad", ctx, param_hint="--foo").format_message() == "Invalid value for --foo: bad"
    assert click.BadParameter("bad", ctx, param_hint=["--foo", "--bar"]).format_message() == "Invalid value for '--foo' / '--bar': bad"
    p = click.Option(["--foo"])
    assert click.BadParameter("bad", ctx, param=p).format_message() == "Invalid value for '--foo': bad"


def test_r6_missing_parameter_format_message_and_param_type():
    _, ctx = _ctx()
    o = click.Option(["--foo"])
    e = click.MissingParameter(ctx=ctx, param=o)
    assert e.param_type is None
    assert e.format_message() == "Missing option '--foo'."
    e = click.MissingParameter(ctx=ctx, param=o, param_type="argument")
    assert e.param_type == "argument"
    assert e.format_message() == "Missing argument '--foo'."


def test_r6_suggestions_and_option_command_names():
    _, ctx = _ctx()
    opts = ["--food", "--bar"]
    e = click.NoSuchOption("--foo", possibilities=opts, ctx=ctx)
    assert e.option_name == "--foo"
    assert e.possibilities == difflib.get_close_matches("--foo", opts) == ["--food"]
    assert e.format_message() == "No such option '--foo'. Did you mean '--food'?"
    e2 = click.NoSuchOption("--xyz", ctx=ctx)
    assert e2.possibilities is None
    assert e2.format_message() == "No such option '--xyz'."

    cmds = ["food", "bar"]
    c = click.NoSuchCommand("foo", possibilities=cmds, ctx=ctx)
    assert c.command_name == "foo"
    assert c.possibilities == difflib.get_close_matches("foo", cmds) == ["food"]
    assert c.format_message() == "No such command 'foo'. Did you mean 'food'?"
    c2 = click.NoSuchCommand("xyz", ctx=ctx)
    assert c2.possibilities is None
    assert c2.format_message() == "No such command 'xyz'."

    b = click.BadOptionUsage("--foo", "bad", ctx)
    assert b.option_name == "--foo"
    assert b.message == "bad"
    assert b.format_message() == "bad"
