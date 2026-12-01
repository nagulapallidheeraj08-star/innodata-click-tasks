# Opt-in wrapping and hanging indents for echo

Adds keyword-only formatting controls to click.utils.echo so callers can indent output and wrap long messages without changing any existing behavior. The feature is useful for aligned status output, help-like blocks, and writing wrapped text to files. All formatting is opt-in: calls that do not use the new parameters behave exactly as before.

## Interface

Extend click.utils.echo with keyword-only parameters: `echo(message=None, file=None, nl=True, err=False, color=None, *, width: int | None = None, initial_indent: str = "", subsequent_indent: str = "") -> None`. Defaults preserve all current behavior. `width` is the maximum output line width in characters, including indentation; `initial_indent` prefixes the first emitted line; `subsequent_indent` prefixes every emitted line after the first. When `width is None`, text is not reflowed and only the indentation is applied. Explicit `\n` characters start new logical lines. Lines containing only whitespace become empty output lines with no indentation. Long words are not split. Raise `TypeError` if a formatting parameter is used with a bytes or bytearray message, or if an indent is not a str. Raise `ValueError` if `width` is less than 1 or if an indent contains a newline. On invalid arguments, raise before writing or flushing. The function still returns None and writes/flushes as before.

## Requirements

- **R1** With `width=None` and non-empty indentation, `echo` prefixes each output line without reflowing: `echo("a\nb", file=buf, initial_indent="> ", subsequent_indent=".. ")` writes exactly `"> a\n.. b\n"`. The first line uses `initial_indent`; every later line uses `subsequent_indent`.
- **R2** With a positive `width` and default indents, text is wrapped at whitespace so that non-blank output lines contain at most `width` characters, except when an individual word is too long to fit. For example, `echo("alpha beta gamma", file=buf, width=12)` writes exactly `"alpha beta\ngamma\n"`.
- **R3** Indentation and wrapping combine as hanging indentation: the first emitted line starts with `initial_indent`, and every continuation line starts with `subsequent_indent`. For example, `echo("alpha beta gamma", file=buf, width=12, initial_indent="> ", subsequent_indent=".. ")` writes exactly `"> alpha beta\n.. gamma\n"`.
- **R4** Explicit newlines are hard line breaks and every logical line is wrapped independently. Blank logical lines, including those created by a trailing newline, are emitted as empty lines with no indentation. For example, `echo("one two three\n\nfour five", file=buf, width=7)` writes exactly `"one two\nthree\n\nfour\nfive\n"`.
- **R5** Formatting arguments are validated before output: `width < 1` raises ValueError, an indent containing `\n` raises ValueError, a non-str indent raises TypeError, and using `width` or a non-empty indent with a bytes or bytearray message raises TypeError. No bytes are written and the stream is not flushed when validation fails.
- **R6** Calls that omit all new parameters keep the current behavior: text and bytes are written to `file` with exactly one appended newline when `nl=True` and none when `nl=False`; `err=True` still selects stderr; ANSI codes are stripped according to the existing color rules; the target stream is flushed; and the return value is None.

This is the Click repository, in `/click`. Behaviour that you are not asked to change must stay the same, and the existing tests must keep passing. Changes to existing tests are discarded before grading.
