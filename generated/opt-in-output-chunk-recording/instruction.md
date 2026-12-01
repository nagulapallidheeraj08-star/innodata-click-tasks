# Opt-in per-write output chunk recording

CliRunner gains an opt-in recording mode that retains each write to captured stdout and stderr as an immutable chunk tagged with its source stream and ordered as it contributed to Result.output. Test suites can assert cross-stream ordering and inspect exact bytes per stream without changing any existing capture default or Result text property. Recording also works in fd capture mode.

## Interface

New public type click.testing.OutputChunk: a NamedTuple with fields stream: Literal['stdout', 'stderr'] and data: bytes. New keyword-only CliRunner.__init__ parameter record_output_chunks: bool = False, added after capture; existing parameters, defaults, and positional behavior are unchanged. New read-only Result.output_chunks property returns tuple[OutputChunk, ...], or () when recording was not enabled. No new exception types are introduced; record_output_chunks follows existing bool-parameter handling.

## Requirements

- **R1** CliRunner(..., record_output_chunks=True) is accepted as a keyword-only argument; omitting it defaults to False and leaves Result.output_chunks equal to the empty tuple ().
- **R2** With recording enabled, Result.output_chunks is a tuple of OutputChunk entries whose stream is either 'stdout' or 'stderr' and whose data contains the exact captured bytes; entries preserve the order in which those bytes were appended to Result.output_bytes.
- **R3** For every recorded run, b''.join(c.data for c in result.output_chunks if c.stream == 'stdout') equals result.stdout_bytes, and the analogous identity holds for 'stderr'; chunk data is never decoded, translated, or newline-normalized.
- **R4** In capture='fd' mode, bytes recovered from fd 1 and fd 2 are recorded when invoke merges them into the capture buffers, appearing as trailing chunks for the corresponding stream while preserving the per-stream concatenation identities from R3.
- **R5** A default CliRunner() with recording omitted still returns the same Result.stdout_bytes, Result.stderr_bytes, Result.output_bytes, Result.stdout, Result.stderr, and Result.output, with the same mixed-stream ordering, as the current implementation; existing capture validation remains unchanged.

This is the Click repository, in `/click`. Behaviour that you are not asked to change must stay the same, and the existing tests must keep passing. Changes to existing tests are discarded before grading.
