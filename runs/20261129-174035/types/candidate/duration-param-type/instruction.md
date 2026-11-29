# Human-readable Duration parameter type

Adds a new `click.types.Duration` parameter type that converts human-readable duration strings such as `1h30m`, `1.5h`, and `250ms` into `datetime.timedelta` values. It is completely opt-in: users must pass `Duration()` as a parameter type, so all existing types, defaults, signatures, and info dictionaries keep their current behavior.

## Interface

Add `click.types.Duration`, a concrete subclass of `click.ParamType[datetime.timedelta]` importable with `from click.types import Duration`. The constructor is `Duration() -> None` and takes no arguments. `name` is `"duration"`. `convert(value: str | datetime.timedelta, param: click.Parameter | None, ctx: click.Context | None) -> datetime.timedelta` returns a supplied `datetime.timedelta` unchanged; otherwise it parses a duration string and returns a new `datetime.timedelta`. Malformed input is reported with `self.fail(f"{value!r} is not a valid duration. Use <number><unit> with units w, d, h, m, s, ms, us.", param, ctx)`, raising `click.BadParameter`. `get_metavar(param, ctx) -> str` returns `"[<number><unit>...]"`; `repr(Duration())` returns `"DURATION"`; inherited `to_info_dict()` returns exactly `{"param_type": "Duration", "name": "duration"}`. No existing type, signature, default, or info dictionary changes.

## Requirements

- **R1** `click.types.Duration().convert("1h30m", None, None)` returns `datetime.timedelta(hours=1, minutes=30)`, and `click.types.Duration().convert(datetime.timedelta(seconds=5), None, None)` returns a `datetime.timedelta` equal to `datetime.timedelta(seconds=5)`.
- **R2** The parser accepts one or more `<number><unit>` tokens, with optional whitespace between a number and its unit and between tokens, and sums all tokens. Supported units are `w`, `d`, `h`, `m`, `s`, `ms`, and `us`; unit letters are matched case-insensitively. Thus `"1h 30m"`, `"1H30M"`, `"90m"`, and `"1w2d"` convert to `timedelta(hours=1, minutes=30)`, `timedelta(hours=1, minutes=30)`, `timedelta(minutes=90)`, and `timedelta(weeks=1, days=2)` respectively.
- **R3** Numeric quantities may be integers or decimal fractions: `"1.5h"` returns `timedelta(minutes=90)` and `"250ms"` returns `timedelta(milliseconds=250)`.
- **R4** Any malformed duration string, including `""`, `"10"`, `"10x"`, `"1h garbage"`, `"1h-30m"`, and `"-1h"`, causes `convert` to raise `click.BadParameter`; its `message` is exactly `f"{value!r} is not a valid duration. Use <number><unit> with units w, d, h, m, s, ms, us."`, and the supplied `param` and `ctx` are preserved on the exception.
- **R5** `Duration().get_metavar(param, ctx)` returns `"[<number><unit>...]"`, `repr(Duration())` returns `"DURATION"`, and `Duration().to_info_dict()` returns exactly `{"param_type": "Duration", "name": "duration"}`.
- **R6** Existing `click.Choice` behavior is unchanged: `click.Choice(["a", "b"]).convert("a", None, None)` returns `"a"`, and `click.Choice(["a", "b"]).to_info_dict()` returns exactly `{"choices": ("a", "b"), "case_sensitive": True, "param_type": "Choice", "name": "choice"}`.

This is the Click repository, in `/click`. Behaviour that you are not asked to change must stay the same, and the existing tests must keep passing. Changes to existing tests are discarded before grading.
