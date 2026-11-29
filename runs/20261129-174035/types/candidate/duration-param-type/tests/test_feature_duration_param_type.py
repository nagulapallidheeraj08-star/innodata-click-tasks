import datetime

import click
import pytest


def test_r1_convert_parses_string_and_passes_through_timedelta():
    from click.types import Duration

    duration = Duration()

    assert duration.convert("1h30m", None, None) == datetime.timedelta(
        hours=1, minutes=30
    )

    value = datetime.timedelta(seconds=5)
    result = duration.convert(value, None, None)
    assert isinstance(result, datetime.timedelta)
    assert result == value


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("1h 30m", datetime.timedelta(hours=1, minutes=30)),
        ("1H30M", datetime.timedelta(hours=1, minutes=30)),
        ("90m", datetime.timedelta(minutes=90)),
        ("1w2d", datetime.timedelta(weeks=1, days=2)),
        ("1 h 30 m", datetime.timedelta(hours=1, minutes=30)),
        (
            "1w2d3h4m5s6ms7us",
            datetime.timedelta(
                weeks=1,
                days=2,
                hours=3,
                minutes=4,
                seconds=5,
                milliseconds=6,
                microseconds=7,
            ),
        ),
        (
            "1W2D3H4M5S6MS7US",
            datetime.timedelta(
                weeks=1,
                days=2,
                hours=3,
                minutes=4,
                seconds=5,
                milliseconds=6,
                microseconds=7,
            ),
        ),
    ],
)
def test_r2_parses_and_sums_duration_tokens(value, expected):
    from click.types import Duration

    assert Duration().convert(value, None, None) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("1.5h", datetime.timedelta(minutes=90)),
        ("1.5 h", datetime.timedelta(minutes=90)),
        ("250ms", datetime.timedelta(milliseconds=250)),
        ("0.25s", datetime.timedelta(milliseconds=250)),
    ],
)
def test_r3_parses_integer_and_decimal_quantities(value, expected):
    from click.types import Duration

    assert Duration().convert(value, None, None) == expected


@pytest.mark.parametrize(
    "value",
    [
        "",
        "10",
        "10x",
        "1h garbage",
        "1h-30m",
        "-1h",
        "1.5",
        "1h30",
        "1h 30",
        "1h,30m",
        "1h30m!",
    ],
)
def test_r4_malformed_duration_raises_bad_parameter_with_exact_message(value):
    from click.types import Duration

    duration = Duration()
    param = click.Option(["--duration"], type=duration)
    ctx = click.Context(click.Command("test"))

    with pytest.raises(click.BadParameter) as exc_info:
        duration.convert(value, param, ctx)

    exc = exc_info.value
    expected_message = (
        f"{value!r} is not a valid duration. "
        "Use <number><unit> with units w, d, h, m, s, ms, us."
    )
    assert exc.message == expected_message
    assert exc.param is param
    assert exc.ctx is ctx


def test_r5_get_metavar():
    from click.types import Duration

    duration = Duration()
    param = click.Option(["--duration"], type=duration)
    ctx = click.Context(click.Command("test"))

    assert duration.get_metavar(param, ctx) == "[<number><unit>...]"


def test_r5_repr():
    from click.types import Duration

    assert repr(Duration()) == "DURATION"


def test_r5_to_info_dict():
    from click.types import Duration

    assert Duration().to_info_dict() == {
        "param_type": "Duration",
        "name": "duration",
    }


def test_r5_name():
    from click.types import Duration

    assert Duration().name == "duration"


def test_r6_choice_behavior_unchanged():
    choice = click.Choice(["a", "b"])

    assert choice.convert("a", None, None) == "a"
    assert choice.to_info_dict() == {
        "choices": ("a", "b"),
        "case_sensitive": True,
        "param_type": "Choice",
        "name": "choice",
    }
