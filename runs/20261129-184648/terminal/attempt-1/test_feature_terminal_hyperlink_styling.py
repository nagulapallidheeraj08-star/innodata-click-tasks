import io

import pytest

import click

ESC = "\x1b"
ST = ESC + "\\"


def _open(link, link_id=None):
    params = "" if link_id is None else f"id={link_id}"
    return f"{ESC}]8;{params};{link}{ST}"


def _close():
    return f"{ESC}]8;;{ST}"


def test_r1_link_wraps_text_exactly():
    assert click.style("docs", link="https://example.com") == (
        _open("https://example.com") + "docs" + f"{ESC}[0m" + _close()
    )


def test_r1_link_wraps_the_unchanged_styled_middle():
    middle = click.style("docs", fg="red", bold=True)
    assert click.style("docs", fg="red", bold=True, link="https://example.com") == (
        _open("https://example.com") + middle + _close()
    )


def test_r1_link_respects_reset_false_inside_middle():
    assert click.style("docs", link="https://example.com", reset=False) == (
        _open("https://example.com") + "docs" + _close()
    )


def test_r2_link_id_changes_only_opening_params():
    assert click.style("docs", link="https://example.com", link_id="guide") == (
        _open("https://example.com", "guide") + "docs" + f"{ESC}[0m" + _close()
    )


def test_r2_omitted_link_id_uses_empty_params():
    expected = _open("https://example.com") + "docs" + f"{ESC}[0m" + _close()
    assert click.style("docs", link="https://example.com", link_id=None) == expected
    assert click.style("docs", link="https://example.com") == expected


def test_r2_link_id_is_inserted_verbatim_when_valid():
    link_id = "guide=1 .-_"
    assert click.style("docs", link="https://example.com", link_id=link_id) == (
        _open("https://example.com", link_id) + "docs" + f"{ESC}[0m" + _close()
    )


@pytest.mark.parametrize(
    "link",
    ["", 0, 1, True, b"https://example.com", ["https://example.com"]],
)
def test_r3_rejects_non_string_or_empty_link(link):
    with pytest.raises(ValueError):
        click.style("docs", link=link)


@pytest.mark.parametrize(
    "link",
    [f"https://example.com/{chr(code)}" for code in range(0x20)]
    + ["https://example.com/\x7f"],
)
def test_r3_rejects_link_with_c0_controls_or_del(link):
    with pytest.raises(ValueError):
        click.style("docs", link=link)


@pytest.mark.parametrize(
    "link_id",
    ["", 0, 1, True, b"guide", ["guide"]],
)
def test_r3_rejects_non_string_or_empty_link_id(link_id):
    with pytest.raises(ValueError):
        click.style("docs", link="https://example.com", link_id=link_id)


@pytest.mark.parametrize(
    "link_id",
    [":", ";", "a:b", "a;b"]
    + [f"id{chr(code)}" for code in range(0x20)]
    + ["id\x7f"],
)
def test_r3_rejects_link_id_with_forbidden_characters(link_id):
    with pytest.raises(ValueError):
        click.style("docs", link="https://example.com", link_id=link_id)


@pytest.mark.parametrize("link_id", ["guide", "", 123])
def test_r3_rejects_link_id_without_link(link_id):
    with pytest.raises(ValueError):
        click.style("docs", link=None, link_id=link_id)


def test_r3_accepts_none_link_and_link_id():
    expected = click.style("docs")
    assert click.style("docs", link=None) == expected
    assert click.style("docs", link=None, link_id=None) == expected
    assert click.style("docs", fg="red", link=None, link_id=None) == click.style(
        "docs", fg="red"
    )
    assert "\x1b]8;" not in click.style("docs", link=None, link_id=None)


def test_r3_allows_otherwise_valid_links_and_ids():
    link = "https://example.com/a;b:c"
    link_id = "guide=1 .-_"
    assert click.style("docs", link=link, link_id=link_id) == (
        _open(link, link_id) + "docs" + f"{ESC}[0m" + _close()
    )


def test_r4_secho_forwards_link_and_bytes_remain_unlinked(tmp_path):
    text_path = tmp_path / "styled.txt"
    with text_path.open("w", encoding="utf-8") as f:
        click.secho(
            "docs",
            file=f,
            color=True,
            link="https://example.com",
            link_id="guide",
        )

    expected = click.style("docs", link="https://example.com", link_id="guide") + "\n"
    assert text_path.read_text(encoding="utf-8") == expected

    link_only_path = tmp_path / "link-only.txt"
    with link_only_path.open("w", encoding="utf-8") as f:
        click.secho("docs", file=f, color=True, link="https://example.com")

    assert link_only_path.read_text(encoding="utf-8") == (
        click.style("docs", link="https://example.com") + "\n"
    )

    bytes_path = tmp_path / "plain.bin"
    with bytes_path.open("wb") as f:
        click.secho(
            b"docs",
            file=f,
            color=True,
            link="https://example.com",
            link_id="guide",
        )

    assert bytes_path.read_bytes() == b"docs\n"


def test_r5_unstyle_removes_style_hyperlinks():
    assert click.unstyle(click.style("docs", link="https://example.com")) == "docs"
    assert (
        click.unstyle(
            click.style("docs", fg="red", link="https://example.com", link_id="guide")
        )
        == "docs"
    )


def test_r5_unstyle_removes_osc8_sequences_and_sgr_but_keeps_other_text():
    raw = (
        "before "
        + f"{ESC}]8;id=guide;https://example.com{ST}"
        + f"{ESC}[31mdocs{ESC}[0m"
        + f"{ESC}]8;;{ST}"
        + " after"
    )
    assert click.unstyle(raw) == "before docs after"

    multiple = (
        f"{_open('https://example.com/a')}one{_close()}"
        " "
        f"{_open('https://example.com/b', 'second')}two{_close()}"
    )
    assert click.unstyle(multiple) == "one two"


def test_r6_style_and_unstyle_defaults_unchanged():
    assert click.style("x") == f"x{ESC}[0m"
    assert click.style("x", fg="red") == f"{ESC}[31mx{ESC}[0m"
    assert click.style("x", reset=False) == "x"
    assert click.unstyle(f"{ESC}[31mx{ESC}[0m") == "x"


def test_r6_secho_default_output_unchanged(tmp_path):
    path = tmp_path / "plain.txt"
    with path.open("w", encoding="utf-8") as f:
        click.secho("hello", file=f, color=True)

    assert path.read_text(encoding="utf-8") == "hello\n"


def test_r6_prompt_default_output_unchanged(monkeypatch):
    prompts = []

    def fake_prompt(text):
        prompts.append(text)
        return "Alice"

    monkeypatch.setattr(click.termui, "visible_prompt_func", fake_prompt)

    assert click.prompt("Name") == "Alice"
    assert prompts == ["Name: "]


def test_r6_confirm_default_output_unchanged(monkeypatch):
    prompts = []

    def fake_prompt(text):
        prompts.append(text)
        return "y"

    monkeypatch.setattr(click.termui, "visible_prompt_func", fake_prompt)

    assert click.confirm("Continue?") is True
    assert prompts == ["Continue? [y/N]: "]


def test_r6_progressbar_default_label_output_unchanged():
    out = io.StringIO()

    with click.progressbar([1, 2], label="Loading", file=out) as bar:
        assert list(bar) == [1, 2]

    assert out.getvalue() == "Loading\n"
