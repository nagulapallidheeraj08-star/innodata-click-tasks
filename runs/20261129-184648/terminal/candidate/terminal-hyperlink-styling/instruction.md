# Opt-in OSC 8 hyperlinks in styled text

Adds an opt-in `link` and optional `link_id` to `click.style`, letting CLI authors make styled text clickable in terminals that support OSC 8 hyperlinks. The extra sequences appear only when requested, so existing styling output and signatures keep their current behavior. `unstyle` also removes the emitted hyperlink wrappers so plain-text consumers get clean text.

## Interface

`click.style(text, fg=None, bg=None, bold=None, dim=None, underline=None, overline=None, italic=None, blink=None, reverse=None, strikethrough=None, reset=True, link=None, link_id=None) -> str`. `link` and `link_id` are `str | None` and default to `None`. Let `ESC` be U+001B and `ST` be `ESC` followed by one backslash. With a link, the result is `ESC]8;<params>;<link>ST` + the exact string that the same call would return without `link` + `ESC]8;;ST`; `<params>` is `id=<link_id>` when `link_id` is given and empty otherwise. `reset` still controls only the SGR reset inside the unchanged middle. `link` must be `None` or a non-empty `str` with no C0 controls (U+0000-U+001F) and no DEL (U+007F); `link_id` must be `None` or a non-empty `str` with no `:`, `;`, C0 controls, or DEL, and may only be given when `link` is not `None`. Any violation raises `ValueError`. `click.secho(..., **styles)` accepts `link` and `link_id` through `**styles` and forwards them to `style`; bytes messages still follow existing `secho` behavior. `click.unstyle(text)` keeps its signature and return type but additionally removes OSC 8 sequences of the form `ESC]8;...ST` from the input.

## Requirements

- **R1** Calling `click.style('docs', link='https://example.com')` returns exactly `ESC]8;;https://example.comST` + `docs` + `ESC[0m` + `ESC]8;;ST`, so the hyperlink opens before the text and closes after the existing trailing SGR reset.
- **R2** Supplying `link_id='guide'` changes only the opening params to `id=guide`: `click.style('docs', link='https://example.com', link_id='guide')` starts with `ESC]8;id=guide;https://example.comST` and still ends with `ESC]8;;ST`; omitting `link_id` produces the empty params from R1.
- **R3** `link` and `link_id` validation is strict: non-string or empty links, links containing C0 controls or DEL, ids containing `:`, `;`, C0 controls, or DEL, and `link_id` without `link` all raise `ValueError`. `link=None` and `link_id=None` are always accepted and produce no hyperlink sequence.
- **R4** With `color=True` and a text file, `click.secho('docs', file=f, link='https://example.com', link_id='guide')` writes exactly `click.style('docs', link='https://example.com', link_id='guide')` plus one newline to `f`. A bytes message written through `secho` does not gain any hyperlink sequences.
- **R5** `click.unstyle(click.style('docs', link='https://example.com')) == 'docs'`; `click.unstyle` removes the OSC 8 open and close sequences emitted by `style` while still removing SGR codes and leaving text outside those sequences unchanged.
- **R6** Existing calls that omit `link` and `link_id` are byte-for-byte unchanged: `style('x') == 'xESC[0m'`, `style('x', fg='red') == 'ESC[31mxESC[0m'`, `style('x', reset=False) == 'x'`, and `unstyle('ESC[31mxESC[0m') == 'x'`; `secho`, `prompt`, `confirm`, and `progressbar` defaults keep their current output and signatures.

This is the Click repository, in `/click`. Behaviour that you are not asked to change must stay the same, and the existing tests must keep passing. Changes to existing tests are discarded before grading.
