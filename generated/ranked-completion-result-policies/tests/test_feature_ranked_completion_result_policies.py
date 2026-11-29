import pytest
import click
from click.shell_completion import (
    BashComplete,
    CompletionItem,
    FishComplete,
    PowerShellComplete,
    ShellComplete,
    ZshComplete,
)


def _comp(cls):
    return cls(click.Command("cli"), {}, "cli", "COMPLETE")


def test_r1_defaults_return_same_items_unchanged():
    assert ShellComplete.filter_completions is False
    assert ShellComplete.deduplicate_completions is False
    assert ShellComplete.sort_completions is False
    assert ShellComplete.max_completions is None

    class Complete(ShellComplete):
        pass

    items = [
        CompletionItem("b", help="B", priority=3),
        CompletionItem("a", type="file", help=None),
        CompletionItem("b", help="B2", priority=-1),
    ]
    snapshot = [(i.value, i.type, i.help, i.priority) for i in items]
    result = _comp(Complete).prepare_completions(items, "z")

    assert isinstance(result, list)
    assert result == items
    assert all(actual is expected for actual, expected in zip(result, items))
    assert [(i.value, i.type, i.help, i.priority) for i in result] == snapshot


@pytest.mark.parametrize("shell_cls", [BashComplete, ZshComplete, FishComplete, PowerShellComplete])
def test_r1_builtin_subclasses_inherit_default_policies(shell_cls):
    items = [
        CompletionItem("b", priority=1),
        CompletionItem("b", priority=100),
        CompletionItem("a", type="file"),
        CompletionItem("c", priority=5),
    ] * 3
    assert _comp(shell_cls).prepare_completions(items, "z") == items


def test_r2_filter_completions_by_case_sensitive_prefix():
    class Complete(ShellComplete):
        filter_completions = True

    items = [
        CompletionItem("foo"),
        CompletionItem("Foo"),
        CompletionItem("foobar"),
        CompletionItem("bar"),
        CompletionItem("xfoo"),
        CompletionItem("fo"),
    ]
    comp = _comp(Complete)
    result = comp.prepare_completions(items, "fo")

    assert result == [items[0], items[2], items[5]]
    assert [i.value for i in result] == ["foo", "foobar", "fo"]
    assert comp.prepare_completions(items, "") == items


def test_r3_deduplicate_by_type_and_value_preserving_first():
    class Complete(ShellComplete):
        deduplicate_completions = True

    first = CompletionItem("alpha", help="first")
    duplicate = CompletionItem("alpha", help="second")
    alpha_file = CompletionItem("alpha", type="file")
    beta = CompletionItem("beta")
    later = CompletionItem("alpha", help="third")
    beta_dir = CompletionItem("beta", type="dir")
    upper = CompletionItem("Alpha")
    items = [first, duplicate, alpha_file, beta, later, beta_dir, upper]

    result = _comp(Complete).prepare_completions(items, "")

    assert result == [first, alpha_file, beta, beta_dir, upper]
    assert result[0] is first
    assert [(i.type, i.value) for i in result] == [
        ("plain", "alpha"),
        ("file", "alpha"),
        ("plain", "beta"),
        ("dir", "beta"),
        ("plain", "Alpha"),
    ]


def test_r4_sort_stably_by_descending_priority():
    class Complete(ShellComplete):
        sort_completions = True

    a = CompletionItem("a", priority=1)
    b = CompletionItem("b", priority=3)
    c = CompletionItem("c", priority=None)
    d = CompletionItem("d")
    e = CompletionItem("e", priority=3)
    f = CompletionItem("f", priority=-1)
    g = CompletionItem("g", priority=0)

    result = _comp(Complete).prepare_completions([a, b, c, d, e, f, g], "")

    assert result == [b, e, a, c, d, g, f]
    assert [i.value for i in result] == ["b", "e", "a", "c", "d", "g", "f"]


@pytest.mark.parametrize(
    "bad_priority",
    [pytest.param("2", id="str"), pytest.param(1.5, id="float"), pytest.param([], id="list")],
)
def test_r4_sort_rejects_non_integer_priority(bad_priority):
    class Complete(ShellComplete):
        sort_completions = True

    with pytest.raises(TypeError):
        _comp(Complete).prepare_completions(
            [CompletionItem("bad", priority=bad_priority)], ""
        )


def test_r5_limit_applies_after_filter_deduplicate_and_sort():
    class Complete(ShellComplete):
        filter_completions = True
        deduplicate_completions = True
        sort_completions = True
        max_completions = 2

    x = CompletionItem("x", priority=100)
    a1 = CompletionItem("a1", priority=1)
    a2 = CompletionItem("a2", priority=5)
    duplicate_a1 = CompletionItem("a1", priority=10)
    a3 = CompletionItem("a3", priority=3)
    a2_file = CompletionItem("a2", type="file", priority=7)
    a4 = CompletionItem("a4", priority=0)
    b = CompletionItem("b", priority=9)

    result = _comp(Complete).prepare_completions(
        [x, a1, a2, duplicate_a1, a3, a2_file, a4, b], "a"
    )

    assert result == [a2_file, a2]
    assert [i.value for i in result] == ["a2", "a2"]
    assert [i.type for i in result] == ["file", "plain"]


def test_r5_zero_limit_returns_empty_list():
    class Complete(ShellComplete):
        max_completions = 0

    items = [CompletionItem("a"), CompletionItem("b")]
    assert _comp(Complete).prepare_completions(items, "") == []


def test_r5_negative_limit_raises_value_error():
    class Complete(ShellComplete):
        max_completions = -1

    with pytest.raises(ValueError):
        _comp(Complete).prepare_completions([CompletionItem("a")], "")


def test_r5_none_limit_keeps_all_items():
    class Complete(ShellComplete):
        max_completions = None

    items = [CompletionItem(str(i)) for i in range(5)]
    assert _comp(Complete).prepare_completions(items, "") == items


def test_r5_limit_larger_than_available_keeps_all_items():
    class Complete(ShellComplete):
        max_completions = 3

    items = [CompletionItem("a"), CompletionItem("b")]
    assert _comp(Complete).prepare_completions(items, "") == items


def test_r5_complete_uses_prepared_completions():
    class Complete(ShellComplete):
        filter_completions = True
        deduplicate_completions = True
        sort_completions = True
        max_completions = 2

        def get_completion_args(self):
            return [], "a"

        def get_completions(self, args, incomplete):
            return [
                CompletionItem("x", priority=100),
                CompletionItem("a1", priority=1),
                CompletionItem("a2", priority=5),
                CompletionItem("a1", priority=10),
                CompletionItem("a3", priority=3),
                CompletionItem("a2", type="file", priority=7),
            ]

        def format_completion(self, item):
            return f"{item.type}:{item.value}"

    assert _comp(Complete).complete() == "file:a2\nplain:a2"


@pytest.mark.parametrize(
    ("shell_cls", "comp_cword", "expected"),
    [
        (
            BashComplete,
            "1",
            "plain,alpha\ndir,mydir\nplain,alpha\nplain,colon:value",
        ),
        (
            ZshComplete,
            "1",
            "\n".join(
                [
                    "plain\nalpha\nAlpha help",
                    "dir\nmydir\n_",
                    "plain\nalpha\nDuplicate",
                    "plain\ncolon\\:value\nhas: colon",
                ]
            ),
        ),
        (
            FishComplete,
            "a",
            "\n".join(
                [
                    "plain,alpha\tAlpha help",
                    "dir,mydir",
                    "plain,alpha\tDuplicate",
                    "plain,colon:value\thas: colon",
                ]
            ),
        ),
        (
            PowerShellComplete,
            "1",
            "\n".join(
                [
                    "plain\nalpha\nAlpha help",
                    "dir\nmydir\n_",
                    "plain\nalpha\nDuplicate",
                    "plain\ncolon:value\nhas: colon",
                ]
            ),
        ),
    ],
)
def test_r6_builtin_complete_output_unchanged(monkeypatch, shell_cls, comp_cword, expected):
    items = [
        CompletionItem("alpha", help="Alpha help", priority=1),
        CompletionItem("mydir", type="dir", priority=5),
        CompletionItem("alpha", help="Duplicate", priority=10),
        CompletionItem("colon:value", help="has: colon", priority=0),
    ]

    class CompletionCommand(click.Command):
        def shell_complete(self, ctx, incomplete):
            return items

    monkeypatch.setenv("COMP_WORDS", "cli a")
    monkeypatch.setenv("COMP_CWORD", comp_cword)
    comp = shell_cls(CompletionCommand("cli"), {}, "cli", "COMPLETE")

    assert comp.complete() == expected


@pytest.mark.parametrize("shell_cls", [BashComplete, ZshComplete, FishComplete, PowerShellComplete])
def test_r6_source_vars_unchanged(shell_cls):
    comp = shell_cls(click.Command("cli"), {}, "my-tool", "_MY_TOOL_COMPLETE")

    assert comp.source_vars() == {
        "complete_func": "_my_tool_completion",
        "complete_var": "_MY_TOOL_COMPLETE",
        "prog_name": "my-tool",
    }
