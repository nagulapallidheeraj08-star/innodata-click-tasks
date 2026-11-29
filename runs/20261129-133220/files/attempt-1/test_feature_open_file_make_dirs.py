import io
import sys

import pytest

import click


@pytest.mark.parametrize("mode", ["w", "a", "x"])
@pytest.mark.parametrize("kwargs", [{}, {"make_dirs": False}])
def test_r1_default_missing_parent_raises_and_creates_no_dirs(tmp_path, mode, kwargs):
    target = tmp_path / "missing" / "nested" / "out.txt"
    with pytest.raises(FileNotFoundError):
        click.open_file(target, mode, **kwargs)
    assert not (tmp_path / "missing").exists()


def test_r1_default_write_to_existing_parent_is_unchanged(tmp_path):
    target = tmp_path / "out.txt"
    with click.open_file(target, "w") as f:
        f.write("default")
    assert target.read_text() == "default"


@pytest.mark.parametrize("mode", ["w", "a", "x", "w+", "wb"])
def test_r2_make_dirs_creates_missing_parents_for_creating_modes(tmp_path, mode):
    target = tmp_path / "one" / "two" / "out.txt"
    stream = click.open_file(target, mode, make_dirs=True)
    stream.close()
    assert target.parent.is_dir()
    assert target.exists()


def test_r2_make_dirs_accepts_existing_parent_directory(tmp_path):
    target = tmp_path / "existing" / "nested" / "out.txt"
    target.parent.mkdir(parents=True)
    with click.open_file(target, "w", make_dirs=True) as f:
        f.write("ok")
    assert target.read_text() == "ok"


def test_r2_make_dirs_handles_filename_without_parent(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with click.open_file("out.txt", "w", make_dirs=True) as f:
        f.write("ok")
    assert (tmp_path / "out.txt").read_text() == "ok"


def test_r2_make_dirs_propagates_oserror_when_parent_is_file(tmp_path):
    blocker = tmp_path / "blocker"
    blocker.write_text("blocker")
    target = blocker / "nested" / "out.txt"
    with pytest.raises(OSError):
        click.open_file(target, "w", make_dirs=True)
    assert blocker.is_file()
    assert blocker.read_text() == "blocker"
    assert not target.exists()


def test_r3_write_and_close_creates_target_with_content(tmp_path):
    target = tmp_path / "written" / "nested" / "out.txt"
    stream = click.open_file(str(target), "w", make_dirs=True)
    stream.write("written content")
    stream.close()
    assert target.read_text() == "written content"


def test_r4_lazy_make_dirs_creates_parent_but_not_target(tmp_path):
    target = tmp_path / "lazy" / "nested" / "out.txt"
    stream = click.open_file(target, "w", lazy=True, make_dirs=True)
    assert target.parent.is_dir()
    assert not target.exists()
    stream.close()
    assert not target.exists()


@pytest.mark.parametrize("mode", ["w", "a", "x"])
def test_r4_lazy_write_creates_target_with_content(tmp_path, mode):
    target = tmp_path / "lazy" / "nested" / "out.txt"
    stream = click.open_file(target, mode, lazy=True, make_dirs=True)
    assert target.parent.is_dir()
    assert not target.exists()
    stream.write("lazy content")
    assert target.exists()
    stream.close()
    assert target.read_text() == "lazy content"


def test_r4_lazy_open_creates_target(tmp_path):
    target = tmp_path / "lazy" / "opened" / "out.txt"
    stream = click.open_file(target, "w", lazy=True, make_dirs=True)
    assert target.parent.is_dir()
    assert not target.exists()
    stream.open()
    assert target.exists()
    stream.close()


def test_r4_lazy_make_dirs_fails_before_returning_wrapper_for_parent_file(tmp_path):
    blocker = tmp_path / "blocker"
    blocker.write_text("blocker")
    target = blocker / "nested" / "out.txt"
    with pytest.raises(OSError):
        click.open_file(target, "w", lazy=True, make_dirs=True)
    assert not target.exists()


@pytest.mark.parametrize("mode", ["r", "rb", "r+"])
def test_r5_read_modes_do_not_create_missing_parents(tmp_path, mode):
    target = tmp_path / "missing" / "nested" / "out.txt"
    with pytest.raises(FileNotFoundError):
        click.open_file(target, mode, make_dirs=True)
    assert not (tmp_path / "missing").exists()


@pytest.mark.parametrize(
    ("mode", "expected"),
    [("r", "data"), ("rb", b"data"), ("r+", "data")],
)
def test_r5_read_modes_still_read_existing_file(tmp_path, mode, expected):
    target = tmp_path / "existing" / "out.txt"
    target.parent.mkdir()
    target.write_text("data")
    with click.open_file(target, mode, make_dirs=True) as f:
        assert f.read() == expected


def test_r5_dash_write_has_no_filesystem_side_effects(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    stdout = io.StringIO()
    monkeypatch.setattr(sys, "stdout", stdout)
    with click.open_file("-", "w", make_dirs=True) as f:
        f.write("to stdout")
    assert stdout.getvalue() == "to stdout"
    assert list(tmp_path.iterdir()) == []


def test_r5_dash_read_has_no_filesystem_side_effects(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    stdin = io.StringIO("from stdin")
    monkeypatch.setattr(sys, "stdin", stdin)
    with click.open_file("-", "r", make_dirs=True) as f:
        assert f.read() == "from stdin"
    assert list(tmp_path.iterdir()) == []


def test_r6_atomic_make_dirs_creates_parents_and_writes_content(tmp_path):
    target = tmp_path / "atomic" / "nested" / "out.txt"
    with click.open_file(target, "w", atomic=True, make_dirs=True) as f:
        f.write("atomic content")
    assert target.parent.is_dir()
    assert target.read_text() == "atomic content"


def test_r6_atomic_make_dirs_replaces_existing_target_content(tmp_path):
    target = tmp_path / "existing" / "out.txt"
    target.parent.mkdir()
    target.write_text("old")
    with click.open_file(target, "w", atomic=True, make_dirs=True) as f:
        f.write("new")
    assert target.read_text() == "new"


def test_r6_atomic_make_dirs_raises_oserror_without_target_for_parent_file(tmp_path):
    blocker = tmp_path / "blocker"
    blocker.write_text("blocker")
    target = blocker / "nested" / "out.txt"
    with pytest.raises(OSError):
        with click.open_file(target, "w", atomic=True, make_dirs=True) as f:
            f.write("never")
    assert blocker.is_file()
    assert blocker.read_text() == "blocker"
    assert not target.exists()


def test_r6_atomic_lazy_make_dirs_writes_content(tmp_path):
    target = tmp_path / "atomic" / "lazy" / "out.txt"
    stream = click.open_file(target, "w", lazy=True, atomic=True, make_dirs=True)
    assert target.parent.is_dir()
    assert not target.exists()
    stream.write("atomic lazy")
    stream.close()
    assert target.read_text() == "atomic lazy"
