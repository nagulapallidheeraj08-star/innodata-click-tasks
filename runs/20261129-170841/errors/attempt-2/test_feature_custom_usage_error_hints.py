import io

import click
import pytest


def _make_ctx(add_help_option=True):
    command = click.Command("cli", add_help_option=add_help_option)
    ctx = click.Context(command, info_name="cli")
    ctx.color = False
    return ctx


def _show(exc):
    stream = io.StringIO()
    result = exc.show(file=stream)
    assert result is None
    return stream.getvalue()


def _auto_help_hint(ctx):
    option = max(ctx.command.get_help_option_names(ctx), key=len)
    return f"Try '{ctx.command_path} {option}' for help."


def _default_output(ctx, message):
    return f"{ctx.get_usage()}\n{_auto_help_hint(ctx)}\n\nError: {message}\n"


def _make_usage_error(ctx, **kwargs):
    return click.UsageError("bad", ctx, **kwargs)


def _make_bad_parameter(ctx, **kwargs):
    return click.BadParameter("bad", ctx, param_hint="--foo", **kwargs)


def _make_missing_parameter(ctx, **kwargs):
    return click.MissingParameter(
        "bad", ctx, param_hint="--foo", param_type="option", **kwargs
    )


def _make_no_such_option(ctx, **kwargs):
    return click.NoSuchOption("--bogus", ctx=ctx, **kwargs)


def _make_no_such_command(ctx, **kwargs):
    return click.NoSuchCommand("bogus", ctx=ctx, **kwargs)


def _make_bad_option_usage(ctx, **kwargs):
    return click.BadOptionUsage("--foo", "bad", ctx, **kwargs)


def _make_bad_argument_usage(ctx, **kwargs):
    return click.BadArgumentUsage("bad", ctx, **kwargs)


_EXCEPTION_CASES = [
    (_make_usage_error, "bad", "bad"),
    (_make_bad_parameter, "Invalid value for --foo: bad", "bad"),
    (_make_missing_parameter, "Missing option --foo. bad", "bad"),
    (
        _make_no_such_option,
        "No such option '--bogus'.",
        "No such option '--bogus'.",
    ),
    (
        _make_no_such_command,
        "No such command 'bogus'.",
        "No such command 'bogus'.",
    ),
    (_make_bad_option_usage, "bad", "bad"),
    (_make_bad_argument_usage, "bad", "bad"),
]


def test_r1_default_usage_error_output_is_unchanged():
    ctx = _make_ctx()
    exc = click.UsageError("bad", ctx)

    assert exc.hint is None
    assert exc.show_usage is True
    assert _show(exc) == _default_output(ctx, "bad")


def test_r1_default_usage_error_without_context_is_unchanged():
    exc = click.UsageError("bad")

    assert exc.hint is None
    assert exc.show_usage is True
    assert _show(exc) == "Error: bad\n"


def test_r2_hint_appears_after_usage_and_help_before_error():
    ctx = _make_ctx()
    exc = click.UsageError("bad", ctx, hint="use --force")

    out = _show(exc)

    assert out == (
        f"{ctx.get_usage()}\n{_auto_help_hint(ctx)}\n\n"
        "Hint: use --force\n"
        "Error: bad\n"
    )
    assert out.count("Hint:") == 1


def test_r2_hint_without_help_option_still_follows_usage():
    ctx = _make_ctx(add_help_option=False)
    exc = click.UsageError("bad", ctx, hint="use --force")

    out = _show(exc)

    assert out == f"{ctx.get_usage()}\n\nHint: use --force\nError: bad\n"
    assert out.count("Hint:") == 1


def test_r2_hint_without_context_is_still_shown():
    exc = click.UsageError("bad", hint="use --force")

    out = _show(exc)

    assert out == "Hint: use --force\nError: bad\n"
    assert out.count("Hint:") == 1


def test_r2_empty_hint_is_rendered_because_it_is_not_none():
    exc = click.UsageError("bad", hint="")

    assert exc.hint == ""
    assert _show(exc) == "Hint: \nError: bad\n"


def test_r2_hint_text_is_emitted_verbatim():
    ctx = _make_ctx()
    hint = "  use '--force' exactly  "
    exc = click.UsageError("bad", ctx, hint=hint)

    out = _show(exc)

    assert out.endswith(f"Hint: {hint}\nError: bad\n")
    assert out.count("Hint:") == 1


def test_r3_show_usage_false_suppresses_usage_and_automatic_help():
    ctx = _make_ctx()
    exc = click.UsageError("bad", ctx, show_usage=False)

    out = _show(exc)

    assert out == "Error: bad\n"
    assert ctx.get_usage() not in out
    assert "Try " not in out


def test_r3_show_usage_false_keeps_custom_hint_before_error():
    ctx = _make_ctx()
    exc = click.UsageError("bad", ctx, hint="fix it", show_usage=False)

    out = _show(exc)

    assert out == "Hint: fix it\nError: bad\n"
    assert ctx.get_usage() not in out
    assert "Try " not in out


def test_r3_show_usage_false_still_formats_the_error_message():
    ctx = _make_ctx()
    exc = click.BadParameter(
        "bad", ctx, param_hint="--foo", hint="fix it", show_usage=False
    )

    assert _show(exc) == "Hint: fix it\nError: Invalid value for --foo: bad\n"


@pytest.mark.parametrize(
    ("factory", "expected_format", "expected_str"),
    _EXCEPTION_CASES,
)
def test_r4_subclasses_accept_keyword_only_options(
    factory, expected_format, expected_str
):
    ctx = _make_ctx()

    default = factory(ctx)
    assert default.hint is None
    assert default.show_usage is True
    assert default.format_message() == expected_format
    assert str(default) == expected_str
    assert _show(default) == _default_output(ctx, expected_format)

    custom = factory(ctx, hint="custom hint", show_usage=False)
    assert custom.hint == "custom hint"
    assert custom.show_usage is False
    assert custom.format_message() == expected_format
    assert str(custom) == expected_str
    assert _show(custom) == f"Hint: custom hint\nError: {expected_format}\n"

    with_usage = factory(ctx, hint="custom hint", show_usage=True)
    assert with_usage.hint == "custom hint"
    assert with_usage.show_usage is True
    assert _show(with_usage) == (
        f"{ctx.get_usage()}\n{_auto_help_hint(ctx)}\n\n"
        f"Hint: custom hint\nError: {expected_format}\n"
    )


def test_r4_new_options_are_keyword_only():
    ctx = _make_ctx()

    calls = [
        lambda: click.UsageError("bad", ctx, "hint", False),
        lambda: click.BadParameter("bad", ctx, None, None, "hint", False),
        lambda: click.MissingParameter(
            "bad", ctx, None, None, None, "hint", False
        ),
        lambda: click.NoSuchOption("--bogus", None, None, ctx, "hint", False),
        lambda: click.NoSuchCommand("bogus", None, None, ctx, "hint", False),
        lambda: click.BadOptionUsage("--foo", "bad", ctx, "hint", False),
        lambda: click.BadArgumentUsage("bad", ctx, "hint", False),
    ]

    for call in calls:
        with pytest.raises(TypeError):
            call()


@pytest.mark.parametrize(
    ("factory", "expected_format", "expected_str"),
    _EXCEPTION_CASES,
)
def test_r5_format_message_and_str_ignore_new_options(
    factory, expected_format, expected_str
):
    ctx = _make_ctx()
    base = factory(ctx)
    custom = factory(ctx, hint="do not leak", show_usage=False)

    assert base.message == custom.message
    assert base.format_message() == expected_format
    assert custom.format_message() == expected_format
    assert str(base) == expected_str
    assert str(custom) == expected_str

    assert "do not leak" not in base.message
    assert "do not leak" not in custom.message
    assert "do not leak" not in custom.format_message()
    assert "do not leak" not in str(custom)


def test_r6_noargs_is_help_error_rejects_new_keyword_arguments():
    ctx = _make_ctx()

    with pytest.raises(TypeError):
        click.NoArgsIsHelpError(ctx, hint="hint")

    with pytest.raises(TypeError):
        click.NoArgsIsHelpError(ctx, show_usage=False)


def test_r6_noargs_is_help_error_shows_only_help():
    ctx = _make_ctx()
    exc = click.NoArgsIsHelpError(ctx)

    out = _show(exc)

    expected = io.StringIO()
    click.echo(ctx.get_help(), file=expected, err=True, color=ctx.color)

    assert out == expected.getvalue()
    assert "Error:" not in out
    assert "Hint:" not in out
