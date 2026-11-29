# Review: open-file-create-parents (REJECTED)

The pipeline accepted this task. Review by Claude (AI assistant) rejected it.

## Findings

1. **Unstated requirement (decisive).** Two tests read `FileError.hint`. Click's
   `FileError` has no such attribute at the base commit (the text is stored in
   `message`), and the instruction does not define it. "Filename-and-hint
   wrapping" refers to the constructor arguments.
   - Attempt 1 failed only on these two tests.
   - The retry prompt showed the solution writer the test names and
     `'FileError' object has no attribute 'hint'`. Attempt 2 then added
     `error.hint = e.strerror`.
   - With that one line removed from the attempt-2 solution: 28 pass, 2 fail.
   - A separate implementation written from the instruction during review:
     28 pass, the same 2 fail.
2. **Empty test.** `test_r4_cleanup_removes_directories_deepest_first` uses a
   path ending in `..`. With the reference solution no directory is created, so
   the test checks no cleanup.
3. **Reference solution bug.** `open_file("a/b/../file.txt", "w",
   create_parents=True)` raises FileNotFoundError, because `os.path.abspath`
   removes `b/..` before parents are created.

Mutation testing and Harbor passed. Neither can detect an unfair test: removing
the undocumented line was counted as a detected fault.

## Upstream check (limited)

No matching code found on the remote branches of pallets/click (main at 08b803c)
or in a search of the fetched source history. Issues and pull requests were not
searched exhaustively.

## Pipeline change

The solution retry now receives only the failed requirement numbers. The test
prompt now forbids relying on names that neither the instruction nor the current
source defines. A self-test case covers the leak. This does not detect findings
2 or 3; manual review is still required.
