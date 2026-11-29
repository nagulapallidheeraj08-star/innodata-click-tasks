# Create parent directories for open_file

Adds an opt-in convenience so callers can write into a nested path without pre-creating directories. It keeps lazy and atomic behavior intact and cleans up only directories it created if opening fails, avoiding stray folders.

## Interface

Add keyword-only parameter `create_parents: bool = False` to `click.utils.open_file`, giving signature `open_file(filename, mode="r", encoding=None, errors="strict", lazy=False, atomic=False, *, create_parents=False) -> t.IO[t.Any]`. Return values and existing exception types are unchanged. When enabled for a non-`"-"` filename and a mode containing `w`, `a`, or `x`, missing parent directories are created recursively before the file is opened; with `lazy=True` this happens on first access. If creation or opening fails, directories created by that call are removed deepest-first only when empty, cleanup errors are suppressed, and the original exception propagates; lazy `OSError`s remain wrapped as `click.exceptions.FileError`.

## Requirements

- **R1** `open_file` accepts a new keyword-only `create_parents` argument defaulting to `False`. With `create_parents=False`, all existing behavior, return types, laziness, atomic replacement, and exceptions are unchanged.
- **R2** With `create_parents=True`, a filename other than `'-'`, and a mode containing at least one of `w`, `a`, or `x`, all missing parent directories of the filename are created recursively before the file is opened. For `lazy=True`, creation is deferred until the first access that opens the file; `open_file` itself does not create directories at call time.
- **R3** Existing parent directories are left untouched, a plain filename with no parent component causes no directory creation, and `create_parents=True` with `'-'`, a read-only mode, or a mode lacking `w`/`a`/`x` has no effect.
- **R4** If parent creation or opening raises an exception, every directory created by that `open_file` call is removed deepest-first, but only if it is empty; cleanup errors are suppressed and the original exception propagates. For `lazy=True`, an `OSError` from parent creation or opening is still raised as `click.exceptions.FileError` using the existing filename-and-hint wrapping, while non-`OSError` exceptions propagate unchanged.
- **R5** Successful calls return the same file-like object as before, and `atomic=True` still writes to a temporary file and replaces the target after the parent directories have been created; no new public exception types are introduced.

This is the Click repository, in `/click`. Behaviour that you are not asked to change must stay the same, and the existing tests must keep passing. Changes to existing tests are discarded before grading.
