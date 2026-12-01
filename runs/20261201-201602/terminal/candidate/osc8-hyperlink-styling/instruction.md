# OSC 8 hyperlink styling

Add opt-in OSC 8 hyperlink support to Click's styling helpers so terminal output can contain clickable links without changing any default output. `click.style` and `click.secho` accept a `link` value, and `click.unstyle` can strip link sequences on request. Terminals that ignore OSC 8 simply show the styled text.

## Interface

`click.style(text, fg=None, bg=None, bold=None, dim=None, underline=None, overline=None, italic=None, blink=None, reverse=None, strikethrough=None, reset=True, link: str | None = None) -> str` adds a trailing `link` keyword (default `None`). For a non-empty `link`, the output is `[existing SGR codes] + OSC8_OPEN + text + OSC8_CLOSE + [reset-all if reset]`, where `OSC8_OPEN` is `]8;;{link}\` and `OSC8_CLOSE` is `]8;;\`. `click.secho(..., link=...)` forwards `link` through its style handling and returns `None`. `click.unstyle(text: str, strip_links: bool = False) -> str` gains a trailing `strip_links` keyword (default `False`); when `True` it removes OSC 8 open and close sequences, including BEL-terminated forms, before stripping SGR codes. An empty `link` or a link containing ESC, BEL, CR, or LF raises `ValueError` before any string is returned; `link=None` preserves existing output byte-for-byte.

## Requirements

- **R1** With no other style arguments, `click.style("hi", link="https://example.com")` returns `"]8;;https://example.com\hi]8;;\[0m"`.
- **R2** All SGR codes precede the OSC 8 open sequence, and the OSC 8 close sequence precedes the reset-all code: `click.style("hi", fg="red", bold=True, link="https://example.com")` returns `"[31m[1m]8;;https://example.com\hi]8;;\[0m"`; with `reset=False` the same string is returned without the final `[0m`.
- **R3** `click.secho("hi", link="https://example.com")` writes exactly `click.style("hi", link="https://example.com")` plus a newline to the selected stream, so it matches `click.echo(click.style("hi", link="https://example.com"))`; `err=True` selects stderr in the same way as `echo`.
- **R4** `click.unstyle(click.style("hi", fg="red", link="https://example.com"), strip_links=True) == "hi"`; `strip_links=True` also removes BEL-terminated OSC 8 sequences, e.g. `click.unstyle("]8;;https://example.comhi]8;;", strip_links=True) == "hi"`.
- **R5** `click.style("hi", link="")` and any call whose `link` contains ESC, BEL, CR, or LF raise `ValueError`; a non-empty link without those characters, such as `"https://example.com/a b"`, is inserted verbatim without escaping or percent-encoding.
- **R6** With `link` omitted and `strip_links` omitted, current behavior is byte-for-byte unchanged: `click.style("hi") == "hi[0m"`, `click.style("hi", fg="red") == "[31mhi[0m"`, `click.style("hi", fg="red", reset=False) == "[31mhi"`, and `click.unstyle("[31mhi[0m") == "hi"`.

This is the Click repository, in `/click`. Behaviour that you are not asked to change must stay the same, and the existing tests must keep passing. Changes to existing tests are discarded before grading.
