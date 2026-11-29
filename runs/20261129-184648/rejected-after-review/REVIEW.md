# Rejected after review (reviewer: Claude, AI assistant)

Both passed the pipeline, including Harbor and mutation testing.

## atomic-open-file-backup
- A 0600 target produced a 0644 .bak file (umask 022).
- After a failed backup copy, a hidden atomic-write temp file remained.
- A test requires the target to stay unchanged on copy failure; the instruction
  does not say so. A try/finally variant of the solution failed only that test.

## terminal-hyperlink-styling
- click.echo keeps OSC 8 codes with color=False or non-terminal output.
- term_len counts the 4-character link "docs" as 37.
- The instruction and tests cover neither.
