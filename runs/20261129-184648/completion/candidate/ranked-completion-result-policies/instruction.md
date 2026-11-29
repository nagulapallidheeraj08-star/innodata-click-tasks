# Opt-in completion result policies

Adds opt-in, shell-agnostic post-processing of completion suggestions. App authors can filter suggestions by the current prefix, remove duplicates, rank by a priority metadata field, and cap the number of results consistently across Bash, Zsh, Fish, and PowerShell. With the new policy settings left at their defaults, all existing completion output is unchanged.

## Interface

Add these public class attributes to ShellComplete: `filter_completions: ClassVar[bool] = False`, `deduplicate_completions: ClassVar[bool] = False`, `sort_completions: ClassVar[bool] = False`, and `max_completions: ClassVar[int | None] = None`. Add `ShellComplete.prepare_completions(self, completions: list[CompletionItem[str]], incomplete: str) -> list[CompletionItem[str]]`. `ShellComplete.complete()` calls `prepare_completions` after `get_completions` and before formatting. The `CompletionItem` constructor signature is unchanged; when sorting is enabled, the existing arbitrary metadata key `priority` is interpreted as an integer, defaulting to 0 when absent or None. A negative `max_completions` raises ValueError; a non-int, non-None `priority` raises TypeError when sorting is enabled. Processing order is filter, deduplicate, sort, limit.

## Requirements

- **R1** ShellComplete exposes prepare_completions(completions, incomplete). With all policy attributes at their defaults, it returns a list containing the same completion items in the same order as the supplied list, without altering any item.
- **R2** When filter_completions is True, prepare_completions keeps only items whose string value starts with incomplete, using case-sensitive matching; an empty incomplete keeps all items.
- **R3** When deduplicate_completions is True, prepare_completions removes later items that have the same (type, value) pair as an earlier item, preserving the first occurrence and the relative order of the remaining items.
- **R4** When sort_completions is True, prepare_completions stably sorts items by descending integer priority metadata; items without priority or with priority None are treated as priority 0, and equal priorities preserve their prior order. A present priority that is not an int or None raises TypeError.
- **R5** When max_completions is an integer N, prepare_completions returns only the first N items after filtering, deduplication, and sorting. N=0 returns an empty list; a negative N raises ValueError. When max_completions is None, no limit is applied.
- **R6** With the new policy attributes at their defaults, every built-in ShellComplete subclass still produces exactly the same complete() string as before for the same completion args and items, and source_vars() still returns exactly the keys complete_func, complete_var, and prog_name with unchanged values.

This is the Click repository, in `/click`. Behaviour that you are not asked to change must stay the same, and the existing tests must keep passing. Changes to existing tests are discarded before grading.
