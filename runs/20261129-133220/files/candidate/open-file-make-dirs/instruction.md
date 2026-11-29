# Create parent directories in open_file

Add an opt-in make_dirs flag to click.open_file so commands can write output to nested paths without manually creating directories. Existing calls keep their exact behavior because the default is False. The flag also works with lazy and atomic writes, and it never creates directories for read-only modes or standard streams.

## Interface

click.open_file(filename: str | os.PathLike[str], mode: str = "r", encoding: str | None = None, errors: str | None = "strict", lazy: bool = False, atomic: bool = False, make_dirs: bool = False) -> t.IO[t.Any]. The new parameter is appended and defaults to False. When make_dirs=True, filename is not "-", and mode contains any of "w", "a", or "x", the parent directory of filename is created with os.makedirs(parent, exist_ok=True) when parent is non-empty. Existing directories are accepted. If directory creation fails, the underlying OSError subclass is propagated (for example NotADirectoryError on Linux when a parent component is a file). For read-only modes, filename="-", or make_dirs=False, no new filesystem side effects occur and the previous return value and errors are unchanged.

## Requirements

- **R1** click.open_file accepts the new optional make_dirs argument with default False; calls that omit it behave exactly as before, including raising FileNotFoundError for a missing parent directory in write mode and creating no directories.
- **R2** When make_dirs=True, mode contains one of "w", "a", or "x", and filename is not "-", all missing parent directories are created before the file is opened or the lazy wrapper is returned; an already existing parent directory is accepted without error.
- **R3** After open_file(path, "w", make_dirs=True) returns, writing to the returned stream and closing it creates the target file with the written content.
- **R4** With lazy=True and make_dirs=True in a file-creating mode, parent directories exist immediately after open_file returns, while the target file itself is not created until the lazy file is first opened or written.
- **R5** make_dirs=True has no effect for read-only modes such as "r", "rb", or "r+" and for filename="-"; no directories are created, and missing read paths still raise FileNotFoundError as before.
- **R6** make_dirs=True composes with atomic=True: missing parents are created, a successful write and close leaves the target file containing the new content, and a parent path that exists but is not a directory causes an OSError subclass to be raised without creating the target file.

This is the Click repository, in `/click`. Behaviour that you are not asked to change must stay the same, and the existing tests must keep passing. Changes to existing tests are discarded before grading.
