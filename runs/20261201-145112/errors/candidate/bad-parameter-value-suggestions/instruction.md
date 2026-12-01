# BadParameter value suggestions

Adds an opt-in way to attach candidate valid values to a BadParameter. When the rejected value is close to one or more candidates, Click appends the existing standardized 'Did you mean ...' text to the parameter's error message. Defaults and all existing BadParameter and MissingParameter output remain unchanged.

## Interface

click.BadParameter.__init__(message: str, ctx: Context | None = None, param: Parameter | None = None, param_hint: Sequence[str] | str | None = None, *, value: object | None = None, possibilities: Iterable[str] | None = None) -> None. New attributes: value: object | None and possibilities: list[str] | None, where possibilities holds the computed close matches or None. format_message() still returns str. Matching uses difflib.get_close_matches(str(value), [str(p) for p in possibilities], n=3) with Python's default cutoff of 0.6; matching is skipped when value is None or possibilities is omitted/empty. When matches exist, format_message() appends one space followed by the existing _format_possibilities output; otherwise it returns the current message unchanged. No new exception type; BadParameter remains a UsageError with exit_code 2.

## Requirements

- **R1** BadParameter accepts the new keyword-only arguments value and possibilities. Calling BadParameter('oops') or using only the existing arguments leaves value and possibilities as None and leaves format_message() equal to the existing result, such as 'Invalid value: oops'.
- **R2** When exactly one candidate is a close match, the suggestion is appended to the existing message. For example, BadParameter('bad json', param_hint='--format', value='jsn', possibilities=['json', 'yaml']).format_message() returns "Invalid value for --format: bad json Did you mean 'json'?". The resulting possibilities attribute is ['json'].
- **R3** When two or three candidates are close matches, the plural form is used, with candidates sorted lexicographically. For example, BadParameter('bad json', param_hint='--format', value='jso', possibilities=['json', 'jsp', 'yaml']).format_message() returns "Invalid value for --format: bad json (Did you mean one of: 'json', 'jsp'?)".
- **R4** When value is provided but no candidate is a close match, no suggestion text is added, no exception is raised, and the possibilities attribute is None. For example, BadParameter('bad json', value='zzz', possibilities=['json', 'yaml']).format_message() remains 'Invalid value: bad json'.
- **R5** Existing BadParameter and MissingParameter behavior remains unchanged when the new arguments are omitted: BadParameter('oops', param_hint='--x').format_message() still returns 'Invalid value for --x: oops', MissingParameter formatting still produces the same missing-option/argument text, and both remain UsageError subclasses with exit_code 2.

This is the Click repository, in `/click`. Behaviour that you are not asked to change must stay the same, and the existing tests must keep passing. Changes to existing tests are discarded before grading.
