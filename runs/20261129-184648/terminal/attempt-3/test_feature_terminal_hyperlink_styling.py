import io

import pytest

import click

ESC = "\x1b"
ST = ESC + "\\"
RESET = ESC + "[0m"

_CONTROL_CHARS = [chr(code) for code in range(0x20)] + ["\x7f"]


def _open_link(link, link_id=None):
    params = "" if link_id is None else f"id={link_id}"
    return f"{ESC}]8;{params};{link}{ST}"


def _close_link():
    return f"{ESC}]8;;{ST}"


def test_r1_link_wraps_text_with_reset_inside_hyperlink():
    link = "https://example.com"
    assert click.style("docs", link=link) == (
        f"{ESC}]8;;{link}{ST}docs{RESET}{ESC}]8;;{ST}"
    )


def test_r1_link_wraps_existing_style_output_without_changing_it():
    link = "https://example.com"
    base = click.style("docs", fg="red", bold=True)
    assert click.style("docs", fg="red", bold=True, link=link) == (
        _open_link(link) + base + _close_link()
    )


def test_r1_reset_false_only_affects_sgr_inside_link():
    link = "https://example.com"
    assert click.style("docs", link=link, reset=False) == (
        f"{ESC}]8;;{link}{ST}docs{ESC}]8;;{ST}"
    )


def test_r2_link_id_sets_only_opening_parameters():
    link = "https://example.com"
    with_id = click.style("docs", link=link, link_id="guide")
    without_id = click.style("docs", link=link)

    assert with_id == (
        f"{ESC}]8;id=guide;{link}{ST}docs{RESET}{ESC}]8;;{ST}"
    )
    assert with_id.startswith(f"{ESC}]8;id=guide;{link}{ST}")
    assert with_id.endswith(f"{ESC}]8;;{ST}")
    assert without_id == (
        f"{ESC}]8;;{link}{ST}docs{RESET}{ESC}]8;;{ST}"
    )
    assert with_id.replace("id=guide", "", 1) == without_id


@pytest.mark.parametrize(
    "link",
    ["", b"https://example.com", 0, 1.5, True, ["https://example.com"]],
)
def test_r3_link_rejects_non_string_or_empty(link):
    with pytest.raises(ValueError):
        click.style("docs", link=link)


@pytest.mark.parametrize("control", _CONTROL_CHARS)
def test_r3_link_rejects_c0_controls_and_del(control):
    with pytest.raises(ValueError):
        click.style("docs", link=f"https://example.com{control}path")


@pytest.mark.parametrize(
    "link_id",
    ["", b"guide", 0, True, ["guide"]],
)
def test_r3_link_id_rejects_non_string_or_empty(link_id):
    with pytest.raises(ValueError):
        click.style("docs", link="https://example.com", link_id=link_id)


@pytest.mark.parametrize(
    "link_id",
    ["guide:1", "guide;1", ":guide", "guide;", ":", ";"],
)
def test_r3_link_id_rejects_colon_and_semicolon(link_id):
    with pytest.raises(ValueError):
        click.style("docs", link="https://example.com", link_id=link_id)


@pytest.mark.parametrize("control", _CONTROL_CHARS)
def test_r3_link_id_rejects_c0_controls_and_del(control):
    with pytest.raises(ValueError):
        click.style(
            "docs",
            link="https://example.com",
            link_id=f"guide{control}",
        )


@pytest.mark.parametrize(
    "kwargs",
    [
        {"link_id": "guide"},
        {"link": None, "link_id": "guide"},
    ],
)
def test_r3_link_id_requires_link(kwargs):
    with pytest.raises(ValueError):
        click.style("docs", **kwargs)


def test_r3_none_values_are_accepted_without_hyperlink():
    assert click.style("docs", link=None) == click.style("docs")
    assert click.style("docs", link=None, link_id=None) == click.style("docs")
    assert click.style("docs", link_id=None) == click.style("docs")


def test_r3_valid_printable_link_and_id_are_accepted():
    link = "https://example.com/a b/\u00fc?q=1"
    link_id = "guide id"
    assert click.style("docs", link=link, link_id=link_id) == (
        f"{ESC}]8;id={link_id};{link}{ST}docs{RESET}{ESC}]8;;{ST}"
    )


def test_r4_secho_forwards_link_and_link_id_to_style(tmp_path):
    link = "https://example.com"
    link_id = "guide"
    out = tmp_path / "out.txt"

    with out.open("w", encoding="utf-8", newline="") as f:
        click.secho("docs", file=f, color=True, link=link, link_id=link_id)

    assert out.read_bytes().decode("utf-8") == (
        click.style("docs", link=link, link_id=link_id) + "\n"
    )


def test_r4_secho_bytes_message_has_no_hyperlink(tmp_path):
    out = tmp_path / "out.bin"

    with out.open("wb") as f:
        click.secho(
            b"docs",
            file=f,
            color=True,
            link="https://example.com",
            link_id="guide",
        )

    assert out.read_bytes() == b"docs\n"


def test_r5_unstyle_removes_hyperlink_from_style_output():
    link = "https://example.com"
    assert click.unstyle(click.style("docs", link=link)) == "docs"
    assert (
        click.unstyle(click.style("docs", link=link, link_id="guide"))
        == "docs"
    )


def test_r5_unstyle_removes_osc8_and_sgr_but_keeps_other_text():
    link = "https://example.com"
    styled = click.style("docs", fg="red", link=link, link_id="guide")
    assert click.unstyle(f"before {styled} after") == "before docs after"


def test_r5_unstyle_removes_raw_osc8_sequences():
    link = "https://example.com"
    text = (
        f"a{ESC}]8;;{link}{ST}"
        f"b{ESC}]8;id=guide;{link}{ST}"
        f"c{ESC}]8;;{ST}d"
    )
    assert click.unstyle(text) == "abcd"


def test_r6_existing_style_and_unstyle_output_unchanged():
    assert click.style("x") == "x" + RESET
    assert click.style("x", fg="red") == ESC + "[31mx" + RESET
    assert click.style("x", reset=False) == "x"
    assert click.unstyle(ESC + "[31mx" + RESET) == "x"


def test_r6_secho_default_output_unchanged():
    class TtyStringIO(io.StringIO):
        def isatty(self):
            return True

    out = TtyStringIO()
    click.secho("hello", file=out)
    assert out.getvalue() == "hello" + RESET + "\n"


def test_r6_prompt_default_text_and_value_unchanged(monkeypatch):
    seen = []

    def fake_prompt(text):
        seen.append(text)
        return ""

    monkeypatch.setattr("click.termui.visible_prompt_func", fake_prompt)

    assert click.prompt("Name", default="World") == "World"
    assert seen == ["Name [World]: "]


def test_r6_confirm_default_text_and_value_unchanged(monkeypatch):
    seen = []

    def fake_prompt(text):
        seen.append(text)
        return ""

    monkeypatch.setattr("click.termui.visible_prompt_func", fake_prompt)

    assert click.confirm("Continue?") is False
    assert seen == ["Continue? [y/N]: "]


def test_r6_progressbar_default_output_unchanged():
    out = io.StringIO()

    with click.progressbar(length=1, label="Working", file=out) as bar:
        bar.update(1)

    assert out.getvalue() == "Working\n"
