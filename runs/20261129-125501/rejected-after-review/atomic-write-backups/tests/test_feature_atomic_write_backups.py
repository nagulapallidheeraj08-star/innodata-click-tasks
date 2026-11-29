import inspect
import os
import pathlib

import pytest


def _backup_path(path):
    return pathlib.Path(os.fspath(path) + ".bak")


def test_r1_default_write_unchanged_and_no_backup(tmp_path):
    import click

    path = tmp_path / "data.txt"
    path.write_bytes(b"old")
    with click.utils.open_file(path, "w") as f:
        assert f.writable()
        f.write("new")
    assert path.read_bytes() == b"new"
    assert not _backup_path(path).exists()


def test_r1_atomic_without_backup_unchanged(tmp_path):
    import click

    path = tmp_path / "data.txt"
    path.write_bytes(b"old")
    with click.utils.open_file(path, "w", atomic=True) as f:
        f.write("new")
    assert path.read_bytes() == b"new"
    assert not _backup_path(path).exists()


def test_r1_backup_false_does_not_create_backup(tmp_path):
    import click

    path = tmp_path / "data.txt"
    path.write_bytes(b"old")
    with click.utils.open_file(path, "w", atomic=True, backup=False) as f:
        f.write("new")
    assert path.read_bytes() == b"new"
    assert not _backup_path(path).exists()


def test_r1_read_mode_unchanged(tmp_path):
    import click

    path = tmp_path / "data.txt"
    path.write_bytes(b"content")
    with click.utils.open_file(path) as f:
        assert f.read() == "content"
    assert path.read_bytes() == b"content"
    assert not _backup_path(path).exists()


def test_r1_backup_is_keyword_only_bool_default_false():
    import click

    param = inspect.signature(click.utils.open_file).parameters["backup"]
    assert param.kind is inspect.Parameter.KEYWORD_ONLY
    assert param.default is False
    assert param.annotation is bool or param.annotation == "bool"


def test_r2_atomic_backup_preserves_previous_contents(tmp_path):
    import click

    path = tmp_path / "data.txt"
    path.write_bytes(b"before")
    bak = _backup_path(path)
    with click.utils.open_file(path, "w", atomic=True, backup=True) as f:
        assert f.writable()
        f.write("after")
    assert path.read_bytes() == b"after"
    assert bak.is_file()
    assert bak.read_bytes() == b"before"


def test_r2_missing_target_creates_no_backup(tmp_path):
    import click

    path = tmp_path / "new.txt"
    bak = _backup_path(path)
    with click.utils.open_file(path, "w", atomic=True, backup=True) as f:
        f.write("created")
    assert path.read_bytes() == b"created"
    assert not bak.exists()


def test_r2_backup_path_uses_os_fspath(tmp_path):
    import click

    class PathLike:
        def __init__(self, raw):
            self.raw = str(raw)

        def __fspath__(self):
            return self.raw

        def __str__(self):
            return "wrong-" + self.raw

    path = tmp_path / "data.txt"
    path.write_bytes(b"before")
    with click.utils.open_file(PathLike(path), "w", atomic=True, backup=True) as f:
        f.write("after")
    assert path.read_bytes() == b"after"
    assert pathlib.Path(str(path) + ".bak").read_bytes() == b"before"


def test_r3_existing_backup_is_overwritten_with_regular_file(tmp_path):
    import click

    path = tmp_path / "data.txt"
    path.write_bytes(b"old")
    bak = _backup_path(path)
    bak.write_bytes(b"stale contents that are much longer")
    with click.utils.open_file(path, "w", atomic=True, backup=True) as f:
        f.write("new")
    assert path.read_bytes() == b"new"
    assert bak.is_file()
    assert not bak.is_symlink()
    assert bak.read_bytes() == b"old"


def test_r4_backup_requires_atomic_and_preserves_existing_target(tmp_path):
    import click

    path = tmp_path / "data.txt"
    path.write_bytes(b"original")
    bak = _backup_path(path)
    with pytest.raises(ValueError):
        click.utils.open_file(path, "w", backup=True)
    assert path.read_bytes() == b"original"
    assert not bak.exists()


def test_r4_invalid_backup_creates_no_files(tmp_path):
    import click

    path = tmp_path / "missing.txt"
    with pytest.raises(ValueError):
        click.utils.open_file(path, "w", backup=True)
    assert not path.exists()
    assert not _backup_path(path).exists()


def test_r4_backup_requires_writable_mode(tmp_path):
    import click

    path = tmp_path / "data.txt"
    path.write_bytes(b"original")
    bak = _backup_path(path)
    with pytest.raises(ValueError):
        click.utils.open_file(path, "r", atomic=True, backup=True)
    assert path.read_bytes() == b"original"
    assert not bak.exists()


def test_r4_backup_rejects_dash_filename():
    import click

    with pytest.raises(ValueError):
        click.utils.open_file("-", "w", atomic=True, backup=True)


def test_r5_lazy_validates_backup_immediately(tmp_path):
    import click

    path = tmp_path / "data.txt"
    path.write_bytes(b"original")
    bak = _backup_path(path)
    with pytest.raises(ValueError):
        click.utils.open_file(path, "w", lazy=True, backup=True)
    assert path.read_bytes() == b"original"
    assert not bak.exists()


def test_r5_lazy_close_intelligently_applies_backup(tmp_path):
    import click

    path = tmp_path / "data.txt"
    path.write_bytes(b"before")
    bak = _backup_path(path)
    f = click.utils.open_file(path, "w", lazy=True, atomic=True, backup=True)
    assert not bak.exists()
    f.write("after")
    assert path.read_bytes() == b"before"
    f.close_intelligently()
    assert path.read_bytes() == b"after"
    assert bak.read_bytes() == b"before"


def test_r5_lazy_context_manager_applies_backup(tmp_path):
    import click

    path = tmp_path / "data.txt"
    path.write_bytes(b"before")
    bak = _backup_path(path)
    with click.utils.open_file(path, "w", lazy=True, atomic=True, backup=True) as f:
        f.write("after")
    assert path.read_bytes() == b"after"
    assert bak.read_bytes() == b"before"


def test_r5_lazy_never_opened_creates_no_backup(tmp_path):
    import click

    path = tmp_path / "data.txt"
    path.write_bytes(b"before")
    bak = _backup_path(path)

    f = click.utils.open_file(path, "w", lazy=True, atomic=True, backup=True)
    f.close_intelligently()
    assert path.read_bytes() == b"before"
    assert not bak.exists()

    with click.utils.open_file(path, "w", lazy=True, atomic=True, backup=True):
        pass
    assert path.read_bytes() == b"before"
    assert not bak.exists()


def test_r6_backup_failure_raises_oserror_and_preserves_target(tmp_path):
    import click

    path = tmp_path / "data.txt"
    path.write_bytes(b"original")
    bak = _backup_path(path)
    bak.mkdir()
    f = click.utils.open_file(path, "w", atomic=True, backup=True)
    f.write("replacement")
    with pytest.raises(OSError):
        f.close()
    assert path.read_bytes() == b"original"
    assert bak.is_dir()


def test_r6_backup_failure_in_context_manager_raises(tmp_path):
    import click

    path = tmp_path / "data.txt"
    path.write_bytes(b"original")
    bak = _backup_path(path)
    bak.mkdir()
    with pytest.raises(OSError):
        with click.utils.open_file(path, "w", atomic=True, backup=True) as f:
            f.write("replacement")
    assert path.read_bytes() == b"original"
    assert bak.is_dir()


def test_r2_docstring_documents_backup_before_atomic_replacement():
    import click
    import click._compat as compat

    docs = []
    for module in (click.utils, compat):
        for obj in vars(module).values():
            if inspect.isclass(obj) or inspect.isfunction(obj):
                docs.append(obj.__doc__ or "")
    text = " ".join(" ".join(docs).split())
    assert ".bak" in text
    assert "before the atomic replacement" in text


def test_r5_backup_option_is_annotated_on_a_helper_class():
    import click
    import click._compat as compat

    classes = []
    for module in (click.utils, compat):
        classes.extend(obj for obj in vars(module).values() if isinstance(obj, type))
    assert any("backup" in getattr(cls, "__annotations__", {}) for cls in classes)


def test_r2_backup_wrapper_state_is_annotated():
    import click
    import click._compat as compat

    wrappers = []
    for module in (click.utils, compat):
        for obj in vars(module).values():
            if isinstance(obj, type):
                annotations = getattr(obj, "__annotations__", {})
                if {"_file", "_path", "_closed"} <= set(annotations):
                    wrappers.append(obj)
    assert wrappers, "expected a class annotating _file, _path, and _closed"
