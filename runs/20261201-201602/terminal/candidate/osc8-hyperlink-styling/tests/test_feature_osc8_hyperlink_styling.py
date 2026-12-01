import pytest

import click

RESET = "\x1b[0m"
LINK = "https://example.com"


def osc8_open(link):
    return f"\x1b]8;;{link}\x1b\\"


def osc8_open_bel(link):
    return f"\x1b]8;;{link}\x07"


def osc8_close():
    return "\x1b]8;;\x1b\\"


def osc8_close_bel():
    return "\x1b]8;;\x07"


def test_r1_style_link_with_no_other_styles():
    assert click.style("hi", link=LINK) == (
        "\x1b]8;;https://example.com\x1b\\hi\x1b]8;;\x1b\\\x1b[0m"
    )


def test_r2_style_link_places_osc8_after_sgr_and_before_reset():
    expected = (
        "\x1b[31m"
        "\x1b[1m"
        + osc8_open(LINK)
        + "hi"
        + osc8_close()
        + RESET
    )
    assert click.style("hi", fg="red", bold=True, link=LINK) == expected
    assert (
        click.style("hi", fg="red", bold=True, link=LINK, reset=False)
        == expected[:-len(RESET)]
    )


def test_r2_all_style_codes_precede_osc8_open():
    expected = (
        "\x1b[31m"
        "\x1b[44m"
        "\x1b[1m"
        "\x1b[2m"
        "\x1b[4m"
        "\x1b[53m"
        "\x1b[3m"
        "\x1b[5m"
        "\x1b[7m"
        "\x1b[9m"
        + osc8_open(LINK)
        + "hi"
        + osc8_close()
        + RESET
    )
    assert click.style(
        "hi",
        fg="red",
        bg="blue",
        bold=True,
        dim=True,
        underline=True,
        overline=True,
        italic=True,
        blink=True,
        reverse=True,
        strikethrough=True,
        link=LINK,
    ) == expected


def test_r3_secho_link_writes_styled_text_to_stdout(capsys):
    expected = click.style("hi", link=LINK) + "\n"
    assert click.secho("hi", link=LINK, color=True) is None
    captured = capsys.readouterr()
    assert captured.out == expected
    assert captured.err == ""


def test_r3_secho_link_err_writes_styled_text_to_stderr(capsys):
    expected = click.style("hi", link=LINK) + "\n"
    assert click.secho("hi", link=LINK, err=True, color=True) is None
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == expected


def test_r4_unstyle_strip_links_from_styled_text():
    styled = click.style("hi", fg="red", link=LINK)
    assert click.unstyle(styled, strip_links=True) == "hi"


def test_r4_unstyle_strip_bel_terminated_link_sequences():
    text = osc8_open_bel(LINK) + "hi" + osc8_close_bel()
    assert click.unstyle(text, strip_links=True) == "hi"


def test_r4_unstyle_strip_mixed_link_sequences_and_keep_other_text():
    text = (
        osc8_open(LINK)
        + "a"
        + osc8_close_bel()
        + "b"
        + osc8_open_bel("https://example.org")
        + "c"
        + osc8_close()
        + "d"
    )
    assert click.unstyle(text, strip_links=True) == "abcd"


def test_r4_unstyle_strip_independent_open_and_close_sequences():
    text = (
        osc8_open(LINK)
        + "a"
        + osc8_close()
        + "b"
        + osc8_close_bel()
        + "c"
        + osc8_open_bel(LINK)
        + "d"
    )
    assert click.unstyle(text, strip_links=True) == "abcd"


def test_r4_unstyle_without_strip_links_keeps_link_sequences():
    styled = click.style("hi", fg="red", link=LINK)
    expected = osc8_open(LINK) + "hi" + osc8_close()
    assert click.unstyle(styled, strip_links=False) == expected
    assert click.unstyle(styled) == expected


INVALID_LINKS = (
    "",
    "\x1b",
    "https://example.com/\x1b",
    "\x07",
    "https://example.com/\x07",
    "\r",
    "https://example.com/\r",
    "\n",
    "https://example.com/\n",
    "https://example.com/\x1b\x07\r\n",
)


@pytest.mark.parametrize("link", INVALID_LINKS)
def test_r5_style_rejects_invalid_link(link):
    with pytest.raises(ValueError):
        click.style("hi", link=link)


@pytest.mark.parametrize("link", INVALID_LINKS)
def test_r5_secho_rejects_invalid_link_before_writing(link, capsys):
    with pytest.raises(ValueError):
        click.secho("hi", link=link, color=True)

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def test_r5_nonempty_link_is_inserted_verbatim():
    link = "https://example.com/a b"
    assert click.style("hi", link=link) == (
        "\x1b]8;;https://example.com/a b\x1b\\hi\x1b]8;;\x1b\\\x1b[0m"
    )


def test_r5_link_none_preserves_existing_style_output():
    assert click.style("hi", link=None) == "hi" + RESET
    assert click.style("hi", fg="red", link=None, reset=False) == "\x1b[31mhi"


def test_r6_style_without_link_is_unchanged():
    assert click.style("hi") == "hi" + RESET
    assert click.style("hi", fg="red") == "\x1b[31mhi" + RESET
    assert click.style("hi", fg="red", reset=False) == "\x1b[31mhi"


def test_r6_unstyle_without_strip_links_is_unchanged():
    assert click.unstyle("\x1b[31mhi" + RESET) == "hi"
