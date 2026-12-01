import pytest
import click


def test_r1_new_arguments_default_to_none_and_are_keyword_only():
    exc = click.BadParameter("oops")
    assert exc.value is None
    assert exc.possibilities is None
    assert exc.format_message() == "Invalid value: oops"

    hinted = click.BadParameter("oops", param_hint="--x")
    assert hinted.value is None
    assert hinted.possibilities is None
    assert hinted.format_message() == "Invalid value for --x: oops"

    with pytest.raises(TypeError):
        click.BadParameter("oops", None, None, None, "value")


def test_r1_explicit_none_arguments_are_accepted():
    exc = click.BadParameter("oops", value=None, possibilities=None)
    assert exc.value is None
    assert exc.possibilities is None
    assert exc.format_message() == "Invalid value: oops"


def test_r2_single_close_match_is_appended():
    exc = click.BadParameter(
        "bad json",
        param_hint="--format",
        value="jsn",
        possibilities=["json", "yaml"],
    )
    assert exc.value == "jsn"
    assert exc.possibilities == ["json"]
    assert isinstance(exc, click.UsageError)
    assert exc.exit_code == 2
    assert exc.format_message() == (
        "Invalid value for --format: bad json Did you mean 'json'?"
    )


def test_r2_zero_value_is_matched_as_a_string():
    exc = click.BadParameter(
        "bad json",
        value=0,
        possibilities=["0", "1"],
    )
    assert exc.value == 0
    assert exc.possibilities == ["0"]
    assert exc.format_message() == "Invalid value: bad json Did you mean '0'?"


def test_r3_two_close_matches_use_plural_form():
    exc = click.BadParameter(
        "bad json",
        param_hint="--format",
        value="jso",
        possibilities=["json", "jsp", "yaml"],
    )
    assert exc.possibilities == ["json", "jsp"]
    assert exc.format_message() == (
        "Invalid value for --format: bad json "
        "(Did you mean one of: 'json', 'jsp'?)"
    )


def test_r3_three_close_matches_are_sorted_lexicographically():
    exc = click.BadParameter(
        "bad json",
        value="abcd",
        possibilities=["abcz", "abcy", "abcx"],
    )
    assert sorted(exc.possibilities) == ["abcx", "abcy", "abcz"]
    assert exc.format_message() == (
        "Invalid value: bad json "
        "(Did you mean one of: 'abcx', 'abcy', 'abcz'?)"
    )


def test_r3_at_most_three_close_matches_are_suggested():
    exc = click.BadParameter(
        "bad json",
        value="abcdefghij",
        possibilities=[
            "abcdefxx",
            "abcdefgxxx",
            "abcdefghxx",
            "abcdefghix",
        ],
    )
    assert exc.possibilities == [
        "abcdefghix",
        "abcdefghxx",
        "abcdefgxxx",
    ]
    assert exc.format_message() == (
        "Invalid value: bad json "
        "(Did you mean one of: 'abcdefghix', 'abcdefghxx', 'abcdefgxxx'?)"
    )


def test_r4_no_close_match_adds_no_suggestion():
    exc = click.BadParameter(
        "bad json",
        value="zzz",
        possibilities=["json", "yaml"],
    )
    assert exc.value == "zzz"
    assert exc.possibilities is None
    assert exc.format_message() == "Invalid value: bad json"


def test_r4_none_value_skips_matching():
    exc = click.BadParameter(
        "bad json",
        value=None,
        possibilities=["json"],
    )
    assert exc.value is None
    assert exc.possibilities is None
    assert exc.format_message() == "Invalid value: bad json"


def test_r4_empty_possibilities_skip_matching():
    exc = click.BadParameter(
        "bad json",
        value="json",
        possibilities=[],
    )
    assert exc.value == "json"
    assert exc.possibilities is None
    assert exc.format_message() == "Invalid value: bad json"


def test_r4_omitted_possibilities_skip_matching():
    exc = click.BadParameter("bad json", value="json")
    assert exc.value == "json"
    assert exc.possibilities is None
    assert exc.format_message() == "Invalid value: bad json"


def test_r5_existing_bad_parameter_output_is_unchanged():
    exc = click.BadParameter("oops", param_hint="--x")
    assert isinstance(exc, click.UsageError)
    assert exc.exit_code == 2
    assert exc.format_message() == "Invalid value for --x: oops"

    plain = click.BadParameter("oops")
    assert isinstance(plain, click.UsageError)
    assert plain.exit_code == 2
    assert plain.format_message() == "Invalid value: oops"


def test_r5_existing_missing_parameter_output_is_unchanged():
    missing_option = click.MissingParameter(
        param_hint="--x",
        param_type="option",
    )
    assert isinstance(missing_option, click.UsageError)
    assert missing_option.exit_code == 2
    assert missing_option.format_message() == "Missing option --x."

    missing_argument = click.MissingParameter(
        param_hint="NAME",
        param_type="argument",
    )
    assert isinstance(missing_argument, click.UsageError)
    assert missing_argument.exit_code == 2
    assert missing_argument.format_message() == "Missing argument NAME."
