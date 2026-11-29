import io
import stat

import pytest

import click


def test_r1_backup_omitted_writes_bytes_and_creates_no_bak(tmp_path):
    path = tmp_path / "data.bin"
    bak = tmp_path / "data.bin.bak"
    path.write_bytes(b"old")

    with click.open_file(path, "wb", atomic=True) as f:
        assert f.writable()
        f.write(b"new")

    assert path.read_bytes() == b"new"
    assert not bak.exists()


def test_r1_backup_false_does_not_touch_existing_bak(tmp_path):
    path = tmp_path / "data.bin"
    bak = tmp_path / "data.bin.bak"
    path.write_bytes(b"old")
    bak.write_bytes(b"leave this alone")

    with click.open_file(path, "wb", atomic=True, backup=False) as f:
        f.write(b"new")

    assert path.read_bytes() == b"new"
    assert bak.read_bytes() == b"leave this alone"


def test_r1_default_non_atomic_behavior_unchanged(tmp_path):
    path = tmp_path / "data.bin"
    bak = tmp_path / "data.bin.bak"
    path.write_bytes(b"old")

    with click.open_file(path, "wb") as f:
        f.write(b"new")

    assert path.read_bytes() == b"new"
    assert not bak.exists()


def test_r2_atomic_backup_preserves_previous_contents(tmp_path):
    path = tmp_path / "data.txt"
    bak = tmp_path / "data.txt.bak"
    old = "old λ".encode()
    new = "new λ".encode()
    path.write_bytes(old)

    with click.open_file(
        path, "w", encoding="utf-8", atomic=True, backup=True
    ) as f:
        assert f.writable()
        f.write(new.decode("utf-8"))

    assert path.read_bytes() == new
    assert bak.is_file()
    assert bak.read_bytes() == old


def test_r2_atomic_backup_missing_target_creates_no_bak(tmp_path):
    path = tmp_path / "new.txt"
    bak = tmp_path / "new.txt.bak"

    with click.open_file(
        path, "w", encoding="utf-8", atomic=True, backup=True
    ) as f:
        f.write("created")

    assert path.read_bytes() == b"created"
    assert not bak.exists()


def test_r2_backup_is_made_when_closing_with_current_target_contents(tmp_path):
    path = tmp_path / "data.bin"
    bak = tmp_path / "data.bin.bak"
    path.write_bytes(b"before open")

    f = click.open_file(path, "wb", atomic=True, backup=True)
    assert not bak.exists()

    f.write(b"from stream")
    assert not bak.exists()

    path.write_bytes(b"changed before close")
    f.close()

    assert path.read_bytes() == b"from stream"
    assert bak.read_bytes() == b"changed before close"


def test_r3_existing_backup_is_overwritten_with_previous_bytes(tmp_path):
    path = tmp_path / "data.bin"
    bak = tmp_path / "data.bin.bak"
    path.write_bytes(b"previous contents")
    bak.write_bytes(b"stale contents that are longer than the previous contents")

    with click.open_file(path, "wb", atomic=True, backup=True) as f:
        f.write(b"current contents")

    assert path.read_bytes() == b"current contents"
    assert bak.is_file()
    assert not bak.is_symlink()
    assert stat.S_ISREG(bak.stat().st_mode)
    assert bak.read_bytes() == b"previous contents"


def test_r4_backup_without_atomic_raises_and_leaves_files_unchanged(tmp_path):
    path = tmp_path / "data.bin"
    bak = tmp_path / "data.bin.bak"
    path.write_bytes(b"original")
    bak.write_bytes(b"stale backup")

    with pytest.raises(ValueError):
        click.open_file(path, "wb", atomic=False, backup=True)

    assert path.read_bytes() == b"original"
    assert bak.read_bytes() == b"stale backup"


def test_r4_backup_without_atomic_creates_no_files(tmp_path):
    path = tmp_path / "missing.bin"
    bak = tmp_path / "missing.bin.bak"

    with pytest.raises(ValueError):
        click.open_file(path, "wb", atomic=False, backup=True)

    assert not path.exists()
    assert not bak.exists()


@pytest.mark.parametrize("mode", ["r", "rt", "rb"])
def test_r4_backup_with_read_only_mode_raises(tmp_path, mode):
    path = tmp_path / "data.txt"
    bak = tmp_path / "data.txt.bak"
    path.write_bytes(b"original")

    with pytest.raises(ValueError):
        click.open_file(path, mode, atomic=True, backup=True)

    assert path.read_bytes() == b"original"
    assert not bak.exists()


def test_r4_backup_read_only_missing_file_raises_valueerror_first(tmp_path):
    path = tmp_path / "missing.txt"
    bak = tmp_path / "missing.txt.bak"

    with pytest.raises(ValueError):
        click.open_file(path, "r", atomic=True, backup=True)

    assert not path.exists()
    assert not bak.exists()


def test_r4_backup_with_dash_filename_raises_valueerror(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.stdout", io.StringIO())

    with pytest.raises(ValueError):
        click.open_file("-", "w", atomic=True, backup=True)

    assert not (tmp_path / "-").exists()
    assert not (tmp_path / "-.bak").exists()


def test_r5_lazy_validates_backup_immediately(tmp_path):
    path = tmp_path / "data.bin"
    bak = tmp_path / "data.bin.bak"
    path.write_bytes(b"original")

    with pytest.raises(ValueError):
        click.open_file(path, "wb", atomic=False, backup=True, lazy=True)

    assert path.read_bytes() == b"original"
    assert not bak.exists()


def test_r5_lazy_with_block_backs_up_on_exit(tmp_path):
    path = tmp_path / "data.txt"
    bak = tmp_path / "data.txt.bak"
    old = "old λ".encode()
    new = "new λ".encode()
    path.write_bytes(old)

    f = click.open_file(
        path, "w", encoding="utf-8", atomic=True, backup=True, lazy=True
    )
    assert not bak.exists()

    with f as stream:
        stream.write(new.decode("utf-8"))

    assert path.read_bytes() == new
    assert bak.read_bytes() == old


def test_r5_lazy_close_intelligently_backs_up(tmp_path):
    path = tmp_path / "data.bin"
    bak = tmp_path / "data.bin.bak"
    path.write_bytes(b"old")

    f = click.open_file(path, "wb", atomic=True, backup=True, lazy=True)
    assert not bak.exists()

    f.write(b"new")
    assert not bak.exists()
    assert path.read_bytes() == b"old"

    f.close_intelligently()

    assert path.read_bytes() == b"new"
    assert bak.read_bytes() == b"old"


def test_r5_lazy_never_opened_creates_no_bak(tmp_path):
    path = tmp_path / "data.bin"
    bak = tmp_path / "data.bin.bak"
    path.write_bytes(b"old")

    f = click.open_file(path, "wb", atomic=True, backup=True, lazy=True)
    assert not bak.exists()

    f.close_intelligently()

    assert not bak.exists()
    assert path.read_bytes() == b"old"


def test_r6_backup_failure_raises_oserror_and_preserves_target(tmp_path):
    path = tmp_path / "data.bin"
    bak = tmp_path / "data.bin.bak"
    old = b"original contents"
    path.write_bytes(old)
    bak.mkdir()

    f = click.open_file(path, "wb", atomic=True, backup=True)
    f.write(b"new contents")

    with pytest.raises(OSError):
        f.close()

    assert path.read_bytes() == old
    assert bak.is_dir()
