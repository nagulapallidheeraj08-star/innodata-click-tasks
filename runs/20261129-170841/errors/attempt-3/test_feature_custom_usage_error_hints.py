import io

import pytest

import click


def _make_ctx():
    return click.Context(click.Command("cmd"), info_name="cmd")


def _capture(exc):
    buf = io.StringIO()
    result = exc.show(file=buf)
    assert result is None
    return buf.getvalue()


def _default_output(ctx, message="bad"):
    return (
        f"{ctx.get_usage()}\n"
        f"Try 'cmd --help' for help.\n\n"
        f"Error: {message}\n"
    )


def test_r1_default_usage_error_unchanged():
    ctx = _make_ctx()
    exc = click.UsageError("bad", ctx)

    assert exc.hint is None
    assert exc.show_usage is True

    out = _capture(exc)
    assert out == _default_output(ctx)
    assert "Hint:" not in out
    assert out.count("Try 'cmd --help' for help.") == 1


def test_r1_default_without_context_unchanged():
    exc = click.UsageError("bad")

    assert exc.hint is None
    assert exc.show_usage is True
    assert _capture(exc) == "Error: bad\n"


def test_r2_hint_appears_after_usage_and_before_error():
    ctx = _make_ctx()
    hint = "use --name, not --nmae (verbatim!)"
    exc = click.UsageError("bad", ctx, hint=hint)

    out = _capture(exc)
    error_line = "Error: bad\n"
    base = _default_output(ctx)
    expected = base[: -len(error_line)] + f"Hint: {hint}\n" + error_line

    assert out == expected
    assert out.count("Hint:") == 1
    assert out.count(f"Hint: {hint}\n") == 1
    assert (
        out.index("Try 'cmd --help' for help.")
        < out.index(f"Hint: {hint}")
        < out.index("Error: bad")
    )


def test_r2_empty_hint_is_not_none_and_is_printed():
    ctx = _make_ctx()
    exc = click.UsageError("bad", ctx, hint="")

    out = _capture(exc)
    assert out.count("Hint:") == 1
    assert "Hint: \n" in out
    assert out.index("Hint:") < out.index("Error: bad")


def test_r2_hint_without_context_is_before_error():
    exc = click.UsageError("bad", hint="fix it")
    assert _capture(exc) == "Hint: fix it\nError: bad\n"


def test_r3_show_usage_false_suppresses_usage_and_automatic_hint():
    ctx = _make_ctx()
    exc = click.UsageError("bad", ctx, show_usage=False)

    out = _capture(exc)
    assert out == "Error: bad\n"
    assert "Usage:" not in out
    assert "Try '" not in out
    assert "Hint:" not in out


def test_r3_show_usage_false_keeps_custom_hint_before_error():
    ctx = _make_ctx()
    exc = click.UsageError("bad", ctx, hint="do X", show_usage=False)

    out = _capture(exc)
    assert out == "Hint: do X\nError: bad\n"
    assert "Usage:" not in out
    assert "Try '" not in out


def test_r3_show_usage_false_without_context():
    exc = click.UsageError("bad", show_usage=False)
    assert _capture(exc) == "Error: bad\n"


def test_r4_subclasses_accept_and_expose_keyword_only_options():
    ctx = _make_ctx()
    cases = [
        click.exceptions.BadParameter(
            "m", ctx, param_hint="--x", hint="H", show_usage=False
        ),
        click.exceptions.MissingParameter(
            "m", ctx, param_hint="--x", param_type="option", hint="H", show_usage=False
        ),
        click.exceptions.NoSuchOption("--x", ctx=ctx, hint="H", show_usage=False),
        click.exceptions.NoSuchCommand("x", ctx=ctx, hint="H", show_usage=False),
        click.exceptions.BadOptionUsage("--x", "m", ctx, hint="H", show_usage=False),
        click.exceptions.BadArgumentUsage("m", ctx, hint="H", show_usage=False),
    ]

    for exc in cases:
        assert exc.hint == "H"
        assert exc.show_usage is False

    hint_only = click.exceptions.BadParameter("m", ctx, hint="H")
    assert hint_only.hint == "H"
    assert hint_only.show_usage is True


def test_r4_subclasses_default_rendering_unchanged():
    ctx = _make_ctx()
    cases = [
        click.exceptions.BadParameter("m", ctx, param_hint="--x"),
        click.exceptions.MissingParameter("m", ctx, param_hint="--x", param_type="option"),
        click.exceptions.NoSuchOption("--x", ctx=ctx),
        click.exceptions.NoSuchCommand("x", ctx=ctx),
        click.exceptions.BadOptionUsage("--x", "m", ctx),
        click.exceptions.BadArgumentUsage("m", ctx),
    ]

    for exc in cases:
        assert exc.hint is None
        assert exc.show_usage is True
        assert _capture(exc) == _default_output(ctx, exc.format_message())


def test_r4_positional_arguments_unchanged():
    ctx = _make_ctx()

    bp = click.exceptions.BadParameter("m", ctx, None, "--x")
    assert bp.ctx is ctx
    assert bp.param is None
    assert bp.param_hint == "--x"
    assert bp.message == "m"

    mp = click.exceptions.MissingParameter("m", ctx, None, "--x", "option")
    assert mp.ctx is ctx
    assert mp.param_type == "option"
    assert mp.param_hint == "--x"
    assert mp.message == "m"

    nso = click.exceptions.NoSuchOption("--x", "custom", ["--x"], ctx)
    assert nso.option_name == "--x"
    assert nso.message == "custom"
    assert nso.ctx is ctx

    nsc = click.exceptions.NoSuchCommand("x", "custom", ["x"], ctx)
    assert nsc.command_name == "x"
    assert nsc.message == "custom"
    assert nsc.ctx is ctx

    bou = click.exceptions.BadOptionUsage("--x", "m", ctx)
    assert bou.option_name == "--x"
    assert bou.message == "m"
    assert bou.ctx is ctx

    bau = click.exceptions.BadArgumentUsage("m", ctx)
    assert bau.message == "m"
    assert bau.ctx is ctx


def test_r4_new_options_are_keyword_only():
    ctx = _make_ctx()

    with pytest.raises(TypeError):
        click.UsageError("m", ctx, "h")

    with pytest.raises(TypeError):
        click.exceptions.BadParameter("m", ctx, None, None, "h")

    with pytest.raises(TypeError):
        click.exceptions.BadOptionUsage("--x", "m", ctx, "h")


def test_r5_usage_error_formatting_ignores_new_options():
    ctx = _make_ctx()
    base = click.UsageError("bad", ctx)
    custom = click.UsageError("bad", ctx, hint="HINT_XYZ", show_usage=False)

    assert custom.format_message() == base.format_message() == "bad"
    assert str(custom) == str(base) == "bad"
    assert custom.message == "bad"
    assert "HINT_XYZ" not in custom.format_message()
    assert "HINT_XYZ" not in str(custom)
    assert "HINT_XYZ" not in custom.message


def test_r5_subclass_formatting_ignores_new_options():
    ctx = _make_ctx()
    pairs = [
        (
            click.exceptions.BadParameter("oops", ctx, param_hint="--n"),
            click.exceptions.BadParameter(
                "oops", ctx, param_hint="--n", hint="HINT_XYZ", show_usage=False
            ),
        ),
        (
            click.exceptions.MissingParameter(
                "oops", ctx, param_hint="--n", param_type="option"
            ),
            click.exceptions.MissingParameter(
                "oops",
                ctx,
                param_hint="--n",
                param_type="option",
                hint="HINT_XYZ",
                show_usage=False,
            ),
        ),
        (
            click.exceptions.NoSuchOption("--nope", possibilities=["--nope"], ctx=ctx),
            click.exceptions.NoSuchOption(
                "--nope",
                possibilities=["--nope"],
                ctx=ctx,
                hint="HINT_XYZ",
                show_usage=False,
            ),
        ),
        (
            click.exceptions.NoSuchCommand("nope", possibilities=["nope"], ctx=ctx),
            click.exceptions.NoSuchCommand(
                "nope",
                possibilities=["nope"],
                ctx=ctx,
                hint="HINT_XYZ",
                show_usage=False,
            ),
        ),
        (
            click.exceptions.BadOptionUsage("--n", "oops", ctx),
            click.exceptions.BadOptionUsage(
                "--n", "oops", ctx, hint="HINT_XYZ", show_usage=False
            ),
        ),
        (
            click.exceptions.BadArgumentUsage("oops", ctx),
            click.exceptions.BadArgumentUsage(
                "oops", ctx, hint="HINT_XYZ", show_usage=False
            ),
        ),
    ]

    for base, custom in pairs:
        assert custom.format_message() == base.format_message()
        assert str(custom) == str(base)
        assert custom.message == base.message
        assert "HINT_XYZ" not in custom.format_message()
        assert "HINT_XYZ" not in str(custom)


def test_r6_noargs_is_help_error_rejects_new_keyword_arguments():
    ctx = _make_ctx()
    cls = click.exceptions.NoArgsIsHelpError

    with pytest.raises(TypeError):
        cls(ctx, hint="h")

    with pytest.raises(TypeError):
        cls(ctx, show_usage=False)


def test_r6_noargs_is_help_error_shows_only_help():
    ctx = _make_ctx()
    exc = click.exceptions.NoArgsIsHelpError(ctx)

    out = _capture(exc)
    assert out == ctx.get_help() + "\n"
    assert "Hint:" not in out
    assert "Error:" not in out
