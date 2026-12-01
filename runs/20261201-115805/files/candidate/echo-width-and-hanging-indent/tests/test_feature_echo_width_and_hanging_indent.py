import io

import pytest

import click


class _RecordingStringIO(io.StringIO):
    def __init__(self) -> None:
        super().__init__()
        self.flush_count = 0

    def flush(self) -> None:
        self.flush_count += 1
        super().flush()


class _RecordingBytesIO(io.BytesIO):
    def __init__(self) -> None:
        super().__init__()
        self.flush_count = 0

    def flush(self) -> None:
        self.flush_count += 1
        super().flush()


def test_r1_indent_without_wrapping():
    buf = io.StringIO()

    result = click.echo(
        "a\nb",
        file=buf,
        initial_indent="> ",
        subsequent_indent=".. ",
    )

    assert result is None
    assert buf.getvalue() == "> a\n.. b\n"


def test_r1_no_reflow_when_width_is_none():
    buf = io.StringIO()

    click.echo(
        "alpha beta gamma\nsecond line here",
        file=buf,
        width=None,
        initial_indent="> ",
        subsequent_indent=".. ",
    )

    assert buf.getvalue() == "> alpha beta gamma\n.. second line here\n"


def test_r1_initial_indent_only_applies_to_first_line():
    buf = io.StringIO()

    click.echo("a\nb\nc", file=buf, initial_indent="*> ")

    assert buf.getvalue() == "*> a\nb\nc\n"


def test_r1_subsequent_indent_applies_to_later_lines():
    buf = io.StringIO()

    click.echo("a\nb\nc", file=buf, subsequent_indent=".. ")

    assert buf.getvalue() == "a\n.. b\n.. c\n"


def test_r2_wraps_at_whitespace():
    buf = io.StringIO()

    click.echo("alpha beta gamma", file=buf, width=12)

    assert buf.getvalue() == "alpha beta\ngamma\n"


def test_r2_non_blank_lines_fit_within_width():
    buf = io.StringIO()

    click.echo("aa bb cc dd ee", file=buf, width=5)

    assert buf.getvalue() == "aa bb\ncc dd\nee\n"

    for line in buf.getvalue().splitlines():
        if line.strip():
            assert len(line) <= 5


def test_r2_long_words_are_not_split():
    buf = io.StringIO()

    click.echo("a extraordinarily end", file=buf, width=5)

    assert buf.getvalue() == "a\nextraordinarily\nend\n"


def test_r3_hanging_indent_wraps_exactly():
    buf = io.StringIO()

    click.echo(
        "alpha beta gamma",
        file=buf,
        width=12,
        initial_indent="> ",
        subsequent_indent=".. ",
    )

    assert buf.getvalue() == "> alpha beta\n.. gamma\n"


def test_r3_width_includes_indentation():
    buf = io.StringIO()

    click.echo(
        "aaa bbb ccc",
        file=buf,
        width=8,
        initial_indent=">> ",
        subsequent_indent=".. ",
    )

    assert buf.getvalue() == ">> aaa\n.. bbb\n.. ccc\n"

    for line in buf.getvalue().splitlines():
        if line.strip():
            assert len(line) <= 8


def test_r4_explicit_newlines_wrap_independently():
    buf = io.StringIO()

    click.echo("one two three\n\nfour five", file=buf, width=7)

    assert buf.getvalue() == "one two\nthree\n\nfour\nfive\n"


def test_r4_whitespace_only_lines_have_no_indent():
    buf = io.StringIO()

    click.echo(
        "a\n   \nb",
        file=buf,
        width=10,
        initial_indent="> ",
        subsequent_indent=".. ",
    )

    assert buf.getvalue() == "> a\n\n.. b\n"


def test_r4_trailing_newline_creates_unindented_blank_line():
    buf = io.StringIO()

    click.echo(
        "a\n",
        file=buf,
        initial_indent="> ",
        subsequent_indent=".. ",
    )

    assert buf.getvalue() == "> a\n\n"


@pytest.mark.parametrize("width", [0, -1, -5])
def test_r5_width_less_than_one_raises_before_output(width):
    buf = _RecordingStringIO()

    with pytest.raises(ValueError):
        click.echo("hello", file=buf, width=width)

    assert buf.getvalue() == ""
    assert buf.flush_count == 0


@pytest.mark.parametrize(
    "kwargs",
    [
        {"initial_indent": ">\n"},
        {"initial_indent": "a\nb"},
        {"subsequent_indent": "\n"},
        {"subsequent_indent": "..\n.."},
    ],
)
def test_r5_indent_with_newline_raises_before_output(kwargs):
    buf = _RecordingStringIO()

    with pytest.raises(ValueError):
        click.echo("hello", file=buf, **kwargs)

    assert buf.getvalue() == ""
    assert buf.flush_count == 0


@pytest.mark.parametrize(
    "kwargs",
    [
        {"initial_indent": None},
        {"initial_indent": 3},
        {"initial_indent": b"> "},
        {"subsequent_indent": None},
        {"subsequent_indent": [".. "]},
    ],
)
def test_r5_non_str_indent_raises_before_output(kwargs):
    buf = _RecordingStringIO()

    with pytest.raises(TypeError):
        click.echo("hello", file=buf, **kwargs)

    assert buf.getvalue() == ""
    assert buf.flush_count == 0


@pytest.mark.parametrize("message", [b"hello", bytearray(b"hello")])
@pytest.mark.parametrize(
    "kwargs",
    [
        {"width": 5},
        {"initial_indent": "> "},
        {"subsequent_indent": ".. "},
        {"width": 5, "initial_indent": "> "},
    ],
)
def test_r5_bytes_with_formatting_raises_before_output(message, kwargs):
    buf = _RecordingBytesIO()

    with pytest.raises(TypeError):
        click.echo(message, file=buf, **kwargs)

    assert buf.getvalue() == b""
    assert buf.flush_count == 0


def test_r5_bytes_with_empty_indents_and_no_width_is_allowed():
    buf = _RecordingBytesIO()

    result = click.echo(
        b"hello",
        file=buf,
        width=None,
        initial_indent="",
        subsequent_indent="",
    )

    assert result is None
    assert buf.getvalue() == b"hello\n"
    assert buf.flush_count > 0


def test_r6_text_default_newline_and_flush():
    buf = _RecordingStringIO()

    result = click.echo("hello", file=buf)

    assert result is None
    assert buf.getvalue() == "hello\n"
    assert buf.flush_count > 0


def test_r6_text_nl_true_appends_exactly_one_newline():
    buf = _RecordingStringIO()

    click.echo("hello\n", file=buf)

    assert buf.getvalue() == "hello\n\n"


def test_r6_text_nl_false_has_no_added_newline():
    buf = _RecordingStringIO()

    result = click.echo("hello", file=buf, nl=False)

    assert result is None
    assert buf.getvalue() == "hello"
    assert buf.flush_count > 0


def test_r6_bytes_default_newline_and_flush():
    buf = _RecordingBytesIO()

    result = click.echo(b"hello", file=buf)

    assert result is None
    assert buf.getvalue() == b"hello\n"
    assert buf.flush_count > 0


def test_r6_bytes_nl_false_has_no_added_newline():
    buf = _RecordingBytesIO()

    result = click.echo(b"hello", file=buf, nl=False)

    assert result is None
    assert buf.getvalue() == b"hello"
    assert buf.flush_count > 0


def test_r6_err_selects_stderr(capsys):
    result = click.echo("to-stderr", err=True)
    captured = capsys.readouterr()

    assert result is None
    assert captured.out == ""
    assert captured.err == "to-stderr\n"


def test_r6_ansi_codes_stripped_for_non_terminal_output():
    buf = _RecordingStringIO()

    click.echo("\x1b[31mred\x1b[0m", file=buf)

    assert buf.getvalue() == "red\n"
    assert buf.flush_count > 0


def test_r6_color_true_keeps_ansi_codes():
    buf = _RecordingStringIO()

    click.echo("\x1b[31mred\x1b[0m", file=buf, color=True)

    assert buf.getvalue() == "\x1b[31mred\x1b[0m\n"
