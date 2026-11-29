# Atomic write backups for open_file

Adds an opt-in backup mode to click.utils.open_file for atomic writes. When enabled, closing the returned stream copies the file being replaced to a sibling .bak file before the atomic rename, so users can recover the previous version after an overwrite. The default behavior is unchanged, and invalid option combinations fail fast with ValueError.

## Interface

click.utils.open_file(filename, mode='r', encoding=None, errors='strict', lazy=False, atomic=False, *, backup=False) -> t.IO[t.Any]. `backup` is a new keyword-only bool defaulting to False. When `backup=True`, the backup path is `os.fspath(filename) + '.bak'`. `backup=True` is valid only with `atomic=True`, a mode that permits writing, and a filename other than '-'; otherwise it raises ValueError immediately, before creating any file. The backup is copied before the atomic replacement. Backup copy failures during close raise OSError. All other parameters, defaults, return types, and existing behavior are unchanged.

## Requirements

- **R1** With `backup` omitted or False, `open_file` behaves exactly as before, writes the same bytes, and never creates a `.bak` file.
- **R2** `open_file(path, 'w', atomic=True, backup=True)` returns a writable stream; after the stream is closed successfully, `path` contains the newly written data and `os.fspath(path) + '.bak'` contains the contents `path` had immediately before the atomic replacement. If `path` did not exist, no `.bak` file is created.
- **R3** If `os.fspath(path) + '.bak'` already exists, it is overwritten with the previous contents of `path`; the backup is a regular file containing exactly those bytes.
- **R4** `backup=True` combined with `atomic=False`, a read-only mode, or `filename='-'` raises ValueError at call time, before any target or backup file is created or modified.
- **R5** With `lazy=True`, validation of `backup` still happens immediately; if the lazy file is opened and then closed via `close_intelligently()` or a `with` block, backup behavior is identical to the non-lazy case. If it is never opened, no `.bak` file is created.
- **R6** If writing the backup fails, for example because `os.fspath(path) + '.bak'` is an existing directory, the close operation raises OSError and leaves `path` unchanged.

This is the Click repository, in `/click`. Behaviour that you are not asked to change must stay the same, and the existing tests must keep passing. Changes to existing tests are discarded before grading.
