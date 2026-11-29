import io
import os

import pytest

import click


def test_r1_default_and_explicit_false_do_not_create_parents(tmp_path):
    default_path = tmp_path / "default" / "nested" / "file.txt"
    with pytest.raises(FileNotFoundError):
        click.utils.open_file(default_path, "w")
    assert not (tmp_path / "default").exists()

    explicit_path = tmp_path / "explicit" / "nested" / "file.txt"
    with pytest.raises(FileNotFoundError):
        click.utils.open_file(explicit_path, "w", create_parents=False)
    assert not (tmp_path / "explicit").exists()


def test_r1_create_parents_is_keyword_only(tmp_path):
    path = tmp_path / "file.txt"
    with pytest.raises(TypeError):
        click.utils.open_file(path, "w", None, "strict", False, False, True)
    assert not path.exists()


def test_r1_false_preserves_return_type_and_write_behavior(tmp_path):
    path = tmp_path / "file.txt"
    f = click.utils.open_file(path, "w", create_parents=False)
    assert isinstance(f, io.TextIOBase)
    f.write("hello")
    f.close()
    assert path.read_text() == "hello"


def test_r1_false_preserves_lazy_and_atomic_behavior(tmp_path):
    lazy_path = tmp_path / "lazy.txt"
    lazy = click.utils.open_file(lazy_path, "w", lazy=True, create_parents=False)
    assert not lazy_path.exists()
    lazy.write("lazy")
    lazy.close()
    assert lazy_path.read_text() == "lazy"

    atomic_path = tmp_path / "atomic.txt"
    atomic = click.utils.open_file(atomic_path, "w", atomic=True, create_parents=False)
    assert not atomic_path.exists()
    atomic.write("atomic")
    assert not atomic_path.exists()
    atomic.close()
    assert atomic_path.read_text() == "atomic"


def test_r2_creates_all_missing_parents_recursively(tmp_path):
    path = tmp_path / "a" / "b" / "c" / "file.txt"
    with click.utils.open_file(path, "w", create_parents=True) as f:
        f.write("content")
    assert path.read_text() == "content"
    assert (tmp_path / "a").is_dir()
    assert (tmp_path / "a" / "b").is_dir()
    assert (tmp_path / "a" / "b" / "c").is_dir()


def test_r2_lazy_defers_parent_creation_until_first_access(tmp_path):
    path = tmp_path / "lazy" / "nested" / "file.txt"
    f = click.utils.open_file(path, "w", lazy=True, create_parents=True)
    assert not (tmp_path / "lazy").exists()
    assert not path.exists()
    f.write("lazy")
    assert (tmp_path / "lazy" / "nested").is_dir()
    f.close()
    assert path.read_text() == "lazy"


@pytest.mark.parametrize("mode", ["a", "x", "w+", "a+", "x+", "wb", "ab", "xb"])
def test_r2_modes_containing_w_a_or_x_create_parents(tmp_path, mode):
    path = tmp_path / mode.replace("+", "plus") / "deep" / "file"
    f = click.utils.open_file(path, mode, create_parents=True)
    try:
        if "b" in mode:
            f.write(b"data")
        else:
            f.write("data")
    finally:
        f.close()
    assert path.parent.is_dir()
    if "b" in mode:
        assert path.read_bytes() == b"data"
    else:
        assert path.read_text() == "data"


def test_r3_existing_parent_is_untouched(tmp_path):
    existing = tmp_path / "existing"
    existing.mkdir()
    sentinel = existing / "sentinel.txt"
    sentinel.write_text("keep")
    path = existing / "file.txt"
    with click.utils.open_file(path, "w", create_parents=True) as f:
        f.write("data")
    assert existing.is_dir()
    assert sentinel.read_text() == "keep"
    assert path.read_text() == "data"


def test_r3_plain_filename_creates_no_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with click.utils.open_file("plain.txt", "w", create_parents=True) as f:
        f.write("data")
    assert (tmp_path / "plain.txt").read_text() == "data"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["plain.txt"]


def test_r3_dash_with_create_parents_has_no_effect(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    with click.utils.open_file("-", "w", create_parents=True) as f:
        f.write("dash")
    assert capsys.readouterr().out == "dash"
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("mode", ["r", "rb", "r+", "rb+"])
def test_r3_read_only_or_non_write_modes_do_not_create_parents(tmp_path, mode):
    path = tmp_path / mode.replace("+", "plus") / "missing" / "file.txt"
    with pytest.raises(FileNotFoundError):
        click.utils.open_file(path, mode, create_parents=True)
    assert not (tmp_path / mode.replace("+", "plus")).exists()


def test_r4_parent_creation_failure_removes_created_directories(tmp_path):
    path = tmp_path / "created" / ("x" * 300) / "file.txt"
    with pytest.raises(OSError):
        click.utils.open_file(path, "w", create_parents=True)
    assert not (tmp_path / "created").exists()


def test_r4_opening_failure_removes_created_directories(tmp_path):
    path = tmp_path / "created" / ("x" * 300)
    with pytest.raises(OSError):
        click.utils.open_file(path, "w", create_parents=True)
    assert not (tmp_path / "created").exists()


def test_r4_cleanup_removes_directories_deepest_first(tmp_path):
    existing = tmp_path / "existing"
    existing.mkdir()
    sentinel = existing / "keep.txt"
    sentinel.write_text("keep")
    path = existing / "created" / "inner" / ".."
    with pytest.raises(OSError):
        click.utils.open_file(path, "w", create_parents=True)
    assert not (existing / "created").exists()
    assert existing.is_dir()
    assert sentinel.read_text() == "keep"


def test_r4_cleanup_keeps_nonempty_created_directories(tmp_path):
    path = tmp_path / "created" / "inner" / "file.txt"
    with pytest.raises(LookupError):
        click.utils.open_file(
            path,
            "w",
            encoding="definitely-not-a-real-encoding",
            create_parents=True,
        )
    assert path.exists()
    assert path.is_file()
    assert (tmp_path / "created").is_dir()
    assert (tmp_path / "created" / "inner").is_dir()


def test_r4_lazy_parent_creation_oserror_is_fileerror_and_cleans_up(tmp_path):
    path = tmp_path / "created" / ("x" * 300) / "file.txt"
    f = click.utils.open_file(path, "w", lazy=True, create_parents=True)
    assert not (tmp_path / "created").exists()
    with pytest.raises(click.exceptions.FileError) as exc_info:
        f.write("data")
    assert exc_info.value.__class__ is click.exceptions.FileError
    assert exc_info.value.filename == os.fspath(path)
    assert isinstance(exc_info.value.__cause__, OSError)
    assert exc_info.value.hint == exc_info.value.__cause__.strerror
    assert not (tmp_path / "created").exists()


def test_r4_lazy_opening_oserror_is_fileerror_and_cleans_up(tmp_path):
    path = tmp_path / "created" / ("x" * 300)
    f = click.utils.open_file(path, "w", lazy=True, create_parents=True)
    assert not (tmp_path / "created").exists()
    with pytest.raises(click.exceptions.FileError) as exc_info:
        f.write("data")
    assert exc_info.value.__class__ is click.exceptions.FileError
    assert exc_info.value.filename == os.fspath(path)
    assert isinstance(exc_info.value.__cause__, OSError)
    assert exc_info.value.hint == exc_info.value.__cause__.strerror
    assert not (tmp_path / "created").exists()


def test_r4_lazy_non_oserror_propagates_unchanged_and_cleans_up(tmp_path):
    path = tmp_path / "created" / "inner" / "file.txt"
    f = click.utils.open_file(path, "wz", lazy=True, create_parents=True)
    assert not (tmp_path / "created").exists()
    with pytest.raises(ValueError):
        f.write("data")
    assert not (tmp_path / "created").exists()


def test_r5_binary_success_returns_file_like_object(tmp_path):
    path = tmp_path / "nested" / "file.bin"
    f = click.utils.open_file(path, "wb", create_parents=True)
    assert isinstance(f, io.BufferedIOBase)
    f.write(b"\x00\x01")
    f.close()
    assert path.read_bytes() == b"\x00\x01"
    assert (tmp_path / "nested").is_dir()


def test_r5_atomic_write_creates_parents_and_replaces_target(tmp_path):
    path = tmp_path / "atomic" / "deep" / "file.txt"
    f = click.utils.open_file(path, "w", atomic=True, create_parents=True)
    try:
        f.write("atomic data")
        assert not path.exists()
    finally:
        f.close()
    assert path.read_text() == "atomic data"
    assert (tmp_path / "atomic" / "deep").is_dir()
    assert [p.name for p in path.parent.iterdir()] == [path.name]
