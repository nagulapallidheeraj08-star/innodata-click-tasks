# Atomic writes with optional backup

Adds an opt-in safety net for atomic writes: when `backup=True`, `open_file` preserves the destination file's previous contents in a sibling `.bak` file just before the atomic replacement. Existing calls keep their current behavior, but tools that overwrite user files can now leave a recoverable copy automatically.

## Interface

Extend `click.utils.open_file(filename, mode='r', encoding=None, errors='strict', lazy=False, atomic=False, *, backup=False) -> t.IO[t.Any]` with the new keyword-only parameter `backup: bool = False`. Existing parameters, defaults, return type, and lazy behavior are unchanged. `backup=True` is valid only when `atomic=True` and `os.fspath(filename) != '-'`; otherwise `ValueError` is raised before the target is opened or modified. For a valid backup write, on the first close of the returned file, if the target exists, its current bytes are copied to `os.fspath(filename) + '.bak'` (replacing any existing backup) before the atomic replacement; if the target does not exist, no backup file is created or modified. With `lazy=True`, the backup is performed at close after the lazy file has been opened; a lazy file that is never opened creates no backup. Copy failures propagate as `OSError`. The existing restrictions of `atomic=True` on file modes remain unchanged.

## Requirements

- **R1** When an existing file is opened with `open_file(path, 'w', atomic=True, backup=True)` in a `with` block, after normal exit the target contains exactly the newly written data and `path + '.bak'` contains exactly the target's previous bytes.
- **R2** When the target file does not exist at close time, `open_file(path, 'w', atomic=True, backup=True)` creates the target but does not create `path + '.bak'`; if a `path + '.bak'` file already exists, its contents are left unchanged.
- **R3** `open_file(path, 'w', backup=True)` with the default `atomic=False` raises `ValueError` without opening or modifying the target, and `open_file('-', 'w', atomic=True, backup=True)` also raises `ValueError` without opening a standard stream.
- **R4** With `open_file(path, 'w', lazy=True, atomic=True, backup=True)`, no `path + '.bak'` file is created by the call or while the returned lazy object remains unopened; after the object is opened and closed, its backup and replacement behavior matches R1.
- **R5** When the new `backup` argument is omitted, `open_file(path, 'w', atomic=True)` still writes the new data to the target and does not create or modify `path + '.bak'`.
- **R6** When the new `backup` argument is omitted, `open_file(path, 'w')` still writes the new data directly to the target and does not create or modify `path + '.bak'`.

This is the Click repository, in `/click`. Behaviour that you are not asked to change must stay the same, and the existing tests must keep passing. Changes to existing tests are discarded before grading.
