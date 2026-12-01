# Review (Claude-assisted), 1 Dec 2026

## bad-parameter-value-suggestions: KEPT
- A second solution, written after reading the tests, passed the feature tests
  and Click's test run.
- Limitations: easy task; click.prompt retry messages do not show suggestions.
- Upstream novelty is not proven.

## atomic-file-writes-with-backups: REJECTED
- The backup is written before mode and encoding are checked. A call that fails
  can overwrite an earlier good backup.
- A symlinked backup path is followed, overwriting the file it points to.
- The feature tests did not catch either problem.
