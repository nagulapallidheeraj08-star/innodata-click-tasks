import click


def test_r1_preserve_line_breaks_formatter_option_changes_write_text():
    formatter = click.HelpFormatter(width=40, preserve_line_breaks=True)
    assert formatter.preserve_line_breaks is True
    assert formatter.write_text("alpha\nbeta") is None
    assert formatter.getvalue() == "alpha\nbeta\n"

    default_formatter = click.HelpFormatter(width=40)
    assert default_formatter.preserve_line_breaks is False
    assert default_formatter.write_text("alpha\nbeta") is None
    assert default_formatter.getvalue() == "alpha beta\n"

    try:
        click.HelpFormatter(2, 40, 80, True)
    except TypeError:
        pass
    else:
        raise AssertionError("preserve_line_breaks must be keyword-only")


def test_r2_preserve_line_breaks_wraps_each_source_line_independently():
    formatter = click.HelpFormatter(width=20, preserve_line_breaks=True)
    formatter.write_text("alpha beta gamma delta\nepsilon")
    assert formatter.getvalue() == "alpha beta gamma\ndelta\nepsilon\n"


def test_r2_preserve_line_breaks_indents_every_wrapped_line():
    formatter = click.HelpFormatter(width=20, preserve_line_breaks=True)
    with formatter.indentation():
        formatter.write_text("alpha beta gamma delta\nepsilon")
    assert formatter.getvalue() == "  alpha beta gamma\n  delta\n  epsilon\n"


def test_r2_preserve_line_breaks_keeps_raw_blocks_unwrapped():
    formatter = click.HelpFormatter(width=20, preserve_line_breaks=True)
    formatter.write_text(
        "intro\n\n\b\nraw line one is too long to fit\nraw line two"
    )
    assert formatter.getvalue() == (
        "intro\n\n"
        "raw line one is too long to fit\n"
        "raw line two\n"
    )


def test_r3_preserve_line_breaks_keeps_blank_lines_as_paragraph_breaks():
    formatter = click.HelpFormatter(width=40, preserve_line_breaks=True)
    formatter.write_text("alpha\nbeta\n\ngamma\ndelta")
    assert formatter.getvalue() == "alpha\nbeta\n\ngamma\ndelta\n"

    default_formatter = click.HelpFormatter(width=40)
    default_formatter.write_text("alpha\nbeta\n\ngamma\ndelta")
    assert default_formatter.getvalue() == "alpha beta\n\ngamma delta\n"


def test_r4_command_help_and_epilog_preserve_manual_line_breaks():
    cmd = click.Command(
        "cli",
        context_settings={
            "preserve_line_breaks": True,
            "terminal_width": 40,
            "max_content_width": 40,
        },
        help="First help line\nSecond help line",
        epilog="First epilog line\nSecond epilog line",
        params=[click.Option(["--name"], help="Name one\nName two")],
        add_help_option=False,
    )
    ctx = cmd.make_context("cli", [])
    try:
        assert ctx.preserve_line_breaks is True
        assert "preserve_line_breaks" not in ctx.to_info_dict()
        assert cmd.get_help(ctx) == (
            "Usage: cli [OPTIONS]\n"
            "\n"
            "  First help line\n"
            "  Second help line\n"
            "\n"
            "Options:\n"
            "  --name TEXT  Name one Name two\n"
            "\n"
            "  First epilog line\n"
            "  Second epilog line"
        )
    finally:
        ctx.close()


def test_r4_group_sections_keep_existing_layout():
    cli = click.Group(
        "cli",
        context_settings={
            "preserve_line_breaks": True,
            "terminal_width": 40,
            "max_content_width": 40,
        },
        help="Group help one\nGroup help two",
        epilog="Group epilog one\nGroup epilog two",
    )
    cli.add_command(click.Command("run", help="Run the thing", add_help_option=False))
    ctx = cli.make_context("cli", ["run"])
    try:
        assert cli.get_help(ctx) == (
            "Usage: cli [OPTIONS] COMMAND [ARGS]...\n"
            "\n"
            "  Group help one\n"
            "  Group help two\n"
            "\n"
            "Options:\n"
            "  --help  Show this message and exit.\n"
            "\n"
            "Commands:\n"
            "  run  Run the thing\n"
            "\n"
            "  Group epilog one\n"
            "  Group epilog two"
        )
    finally:
        ctx.close()


def test_r4_context_preserve_line_breaks_resolves_and_inherits():
    parent_cmd = click.Command("parent")
    parent = click.Context(
        parent_cmd, info_name="parent", preserve_line_breaks=True
    )
    assert parent.preserve_line_breaks is True

    inherited = click.Context(
        click.Command("child"), parent=parent, info_name="child"
    )
    assert inherited.preserve_line_breaks is True

    explicit_off = click.Context(
        click.Command("child"),
        parent=parent,
        info_name="child",
        preserve_line_breaks=False,
    )
    assert explicit_off.preserve_line_breaks is False

    parent_off = click.Context(
        parent_cmd, info_name="parent", preserve_line_breaks=False
    )
    assert parent_off.preserve_line_breaks is False

    inherited_off = click.Context(
        click.Command("child"), parent=parent_off, info_name="child"
    )
    assert inherited_off.preserve_line_breaks is False

    explicit_on = click.Context(
        click.Command("child"),
        parent=parent_off,
        info_name="child",
        preserve_line_breaks=True,
    )
    assert explicit_on.preserve_line_breaks is True

    top_level = click.Context(click.Command("top"), info_name="top")
    assert top_level.preserve_line_breaks is False


def test_r4_make_formatter_passes_keyword_only_when_enabled():
    class RecordingFormatter(click.HelpFormatter):
        def __init__(self, *args, **kwargs):
            self.received_args = args
            self.received_kwargs = kwargs
            super().__init__(*args, **kwargs)

    parent = click.Context(
        click.Command("parent"),
        info_name="parent",
        terminal_width=30,
        max_content_width=40,
        preserve_line_breaks=True,
    )
    parent.formatter_class = RecordingFormatter
    parent_formatter = parent.make_formatter()
    assert parent_formatter.received_kwargs["width"] == 30
    assert parent_formatter.received_kwargs["max_width"] == 40
    assert parent_formatter.received_kwargs["preserve_line_breaks"] is True

    child = click.Context(
        click.Command("child"), parent=parent, info_name="child"
    )
    child.formatter_class = RecordingFormatter
    child_formatter = child.make_formatter()
    assert child_formatter.received_kwargs["width"] == 30
    assert child_formatter.received_kwargs["max_width"] == 40
    assert child_formatter.received_kwargs["preserve_line_breaks"] is True

    disabled = click.Context(
        click.Command("disabled"),
        info_name="disabled",
        terminal_width=30,
        max_content_width=40,
    )
    disabled.formatter_class = RecordingFormatter
    disabled_formatter = disabled.make_formatter()
    assert disabled_formatter.received_kwargs["width"] == 30
    assert disabled_formatter.received_kwargs["max_width"] == 40
    assert "preserve_line_breaks" not in disabled_formatter.received_kwargs


def test_r5_to_info_dict_has_no_preserve_line_breaks_key():
    cmd = click.Command(
        "cli",
        help="Help text",
        epilog="Epilog text",
        add_help_option=False,
    )
    ctx = click.Context(cmd, info_name="cli")
    info = ctx.to_info_dict()
    assert "preserve_line_breaks" not in info
    assert info == {
        "command": {
            "name": "cli",
            "params": [],
            "help": "Help text",
            "epilog": "Epilog text",
            "short_help": None,
            "hidden": False,
            "deprecated": False,
        },
        "info_name": "cli",
        "allow_extra_args": False,
        "allow_interspersed_args": True,
        "ignore_unknown_options": False,
        "auto_envvar_prefix": None,
    }


def test_r5_default_help_formatter_text_and_write_dl_are_unchanged():
    formatter = click.HelpFormatter(width=40)
    formatter.write_text("alpha\nbeta\n\ngamma\ndelta")
    assert formatter.getvalue() == "alpha beta\n\ngamma delta\n"

    dl = click.HelpFormatter(width=30)
    dl.write_dl(
        [
            ("--alpha", "one two three four five six seven eight nine"),
            ("--b", "short"),
        ]
    )
    assert dl.getvalue() == (
        "--alpha  one two three four\n"
        "         five six seven\n"
        "         eight nine\n"
        "--b      short\n"
    )


def test_r5_default_command_help_is_unchanged():
    cmd = click.Command(
        "cli",
        help="First help line\nSecond help line",
        epilog="First epilog line\nSecond epilog line",
        params=[click.Option(["--name"], help="Name to use")],
        add_help_option=False,
    )
    ctx = click.Context(
        cmd,
        info_name="cli",
        terminal_width=40,
        max_content_width=40,
    )
    assert cmd.get_help(ctx) == (
        "Usage: cli [OPTIONS]\n"
        "\n"
        "  First help line Second help line\n"
        "\n"
        "Options:\n"
        "  --name TEXT  Name to use\n"
        "\n"
        "  First epilog line Second epilog line"
    )
