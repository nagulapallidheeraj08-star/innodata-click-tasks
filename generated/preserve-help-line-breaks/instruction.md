# Preserve explicit line breaks in help text

Adds an opt-in formatter and context setting that keeps the author's manual line breaks inside command help and epilog text while still wrapping overlong lines to the configured width. Paragraph breaks remain paragraph breaks, and every existing default output stays byte-for-byte the same.

## Interface

Add keyword-only `preserve_line_breaks: bool = False` to `HelpFormatter.__init__` after `max_width`, stored as the public bool attribute `HelpFormatter.preserve_line_breaks`. Add `preserve_line_breaks: bool | None = None` as the final parameter of `Context.__init__` after `show_default`; `Context.preserve_line_breaks` is always a bool, inheriting the parent value when the argument is `None` and otherwise resolving to `False`. `Context.make_formatter()` passes `preserve_line_breaks=True` to `formatter_class` only when the resolved attribute is true; when it is false it passes exactly the previous `width` and `max_width` arguments. `HelpFormatter.write_text(text) -> None` keeps its signature and return value, but when `self.preserve_line_breaks` is true it preserves explicit line breaks as described. Existing `\b` raw blocks continue to be emitted without rewrapping. No new exception types are introduced, and `Context.to_info_dict()` gains no key.

## Requirements

- **R1** With `preserve_line_breaks=True`, `HelpFormatter(width=40, preserve_line_breaks=True).write_text('alpha\nbeta')` writes exactly `'alpha\nbeta\n'`; with the default `preserve_line_breaks=False` the same call writes exactly `'alpha beta\n'`.
- **R2** With `preserve_line_breaks=True`, every non-empty source line is wrapped independently at the formatter width, and the formatter's current indentation is applied to every resulting output line. For example, `HelpFormatter(width=20, preserve_line_breaks=True).write_text('alpha beta gamma delta\nepsilon')` writes exactly `'alpha beta gamma\ndelta\nepsilon\n'`; no text from the first source line is merged with `epsilon`.
- **R3** With `preserve_line_breaks=True`, blank source lines remain paragraph separators: `HelpFormatter(width=40, preserve_line_breaks=True).write_text('alpha\nbeta\n\ngamma\ndelta')` writes exactly `'alpha\nbeta\n\ngamma\ndelta\n'`, while the default formatter writes `'alpha beta\n\ngamma delta\n'`.
- **R4** A command created with `context_settings={'preserve_line_breaks': True}` renders manual line breaks in its `help` and `epilog` text as separate output lines, each indented by the normal two spaces, while usage, options, and commands sections keep their existing layout. A child context with `preserve_line_breaks=None` inherits the parent's resolved setting, and `make_formatter()` only passes the new keyword when the resolved setting is true.
- **R5** `Context.to_info_dict()` returns exactly the same keys and values as before with no `preserve_line_breaks` key, and default `HelpFormatter` output plus default `Command.get_help()` output, including `write_dl` alignment and wrapping, is byte-for-byte unchanged.

This is the Click repository, in `/click`. Behaviour that you are not asked to change must stay the same, and the existing tests must keep passing. Changes to existing tests are discarded before grading.
