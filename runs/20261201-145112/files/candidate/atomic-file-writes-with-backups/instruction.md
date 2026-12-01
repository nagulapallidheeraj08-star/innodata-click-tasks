# Atomic file writes with opt-in backups

Adds a new file helper that extends Click's atomic write support with an optional backup of the file being replaced. Users can safely rewrite configuration or output files while retaining the previous contents under a chosen suffix. Existing open_file() and echo() behavior remains unchanged.

## Interface

click.utils.open_file_with_backup(filename: str | os.PathLike[str], mode: str = 'w', encoding: str | None = None, errors: str | None = 'strict', backup_suffix: str = '.bak') -> t.IO[t.Any]. It returns the same kind of stream as click.utils.open_file(filename, mode, encoding, errors, atomic=True). Before opening, if filename is not '-' and an existing regular file is present, its contents and metadata are copied to os.fspath(filename) + backup_suffix, overwriting that backup path. No backup is created when the target does not exist or filename is '-'. An empty backup_suffix raises ValueError before touching the filesystem. Read-only and append modes raise ValueError through the atomic open path. Filesystem errors propagate as OSError.

## Requirements

- **R1** `from click.utils import open_file_with_backup` succeeds, and calling it with `filename='out.txt', mode='w'` returns a writable stream whose `close()` replaces `out.txt` with the written text.
- **R2** When `out.txt` already exists and `open_file_with_backup('out.txt')` is used to write new content, after the stream is closed `out.txt` contains the new content and `out.txt.bak` contains the original content; the backup's permission bits match the original file's permission bits.
- **R3** When the target file does not exist, `open_file_with_backup` creates it with the written content and does not create a file named `out.txt.bak`.
- **R4** Passing a non-default suffix such as `backup_suffix='.orig'` creates the backup at `out.txt.orig` instead of `out.txt.bak`.
- **R5** Passing `backup_suffix=''` raises `ValueError` and leaves any existing target file and its contents unchanged.
- **R6** `click.utils.open_file('out.txt', 'w', atomic=True)` still writes the new content to `out.txt` and does not create `out.txt.bak`, confirming that the existing atomic API has no implicit backup behavior.

This is the Click repository, in `/click`. Behaviour that you are not asked to change must stay the same, and the existing tests must keep passing. Changes to existing tests are discarded before grading.
