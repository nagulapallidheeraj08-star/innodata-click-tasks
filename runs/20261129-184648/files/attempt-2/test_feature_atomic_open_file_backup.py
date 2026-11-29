import pytest

from click.utils import open_file


def _backup_path(path):
    return path.parent / (path.name + ".bak")


def test_r1_atomic_backup_preserves_previous_contents(tmp_path):
    target = tmp_path / "data.txt"
    old = b"old\r\nbytes\x00"
    target.write_bytes(old)

    backup = _backup_path(target)
    backup.write_bytes(b"stale backup")

    with open_file(target, "w", atomic=True, backup=True) as f:
        f.write("new contents")

    assert target.read_bytes() == b"new contents"
    assert backup.read_bytes() == old


def test_r1_backup_uses_target_contents_at_close(tmp_path):
    target = tmp_path / "data.txt"
    target.write_bytes(b"original")
    backup = _backup_path(target)

    with open_file(target, "w", atomic=True, backup=True) as f:
        f.write("replacement")
        target.write_bytes(b"changed before close")

    assert target.read_bytes() == b"replacement"
    assert backup.read_bytes() == b"changed before close"


def test_r1_backup_only_on_first_close(tmp_path):
    target = tmp_path / "data.txt"
    target.write_bytes(b"original")
    backup = _backup_path(target)

    f = open_file(target, "w", atomic=True, backup=True)
    f.write("replacement")
    f.close()

    assert target.read_bytes() == b"replacement"
    assert backup.read_bytes() == b"original"

    f.close()

    assert target.read_bytes() == b"replacement"
    assert backup.read_bytes() == b"original"


def test_r1_backup_copy_failure_raises_oserror(tmp_path):
    target = tmp_path / "data.txt"
    target.write_bytes(b"original")

    backup = _backup_path(target)
    backup.mkdir()
    (backup / target.name).mkdir()

    f = open_file(target, "w", atomic=True, backup=True)
    f.write("replacement")

    with pytest.raises(OSError):
        f.close()

    assert target.read_bytes() == b"original"


def test_r2_missing_target_creates_no_backup(tmp_path):
    target = tmp_path / "new.txt"

    with open_file(str(target), "w", atomic=True, backup=True) as f:
        f.write("new")

    assert target.read_bytes() == b"new"
    assert not _backup_path(target).exists()


def test_r2_missing_target_leaves_existing_backup_unchanged(tmp_path):
    target = tmp_path / "new.txt"
    backup = _backup_path(target)
    backup.write_bytes(b"keep me")

    with open_file(target, "w", atomic=True, backup=True) as f:
        f.write("new")

    assert target.read_bytes() == b"new"
    assert backup.read_bytes() == b"keep me"


def test_r2_target_deleted_before_close_creates_no_backup(tmp_path):
    target = tmp_path / "data.txt"
    target.write_bytes(b"old")
    backup = _backup_path(target)
    backup.write_bytes(b"keep me")

    with open_file(target, "w", atomic=True, backup=True) as f:
        f.write("new")
        target.unlink()

    assert target.read_bytes() == b"new"
    assert backup.read_bytes() == b"keep me"


def test_r3_backup_without_atomic_leaves_existing_target_unchanged(tmp_path):
    target = tmp_path / "data.txt"
    target.write_bytes(b"original")

    with pytest.raises(ValueError):
        open_file(target, "w", backup=True)

    assert target.read_bytes() == b"original"
    assert not _backup_path(target).exists()


def test_r3_backup_without_atomic_does_not_create_target(tmp_path):
    target = tmp_path / "new.txt"

    with pytest.raises(ValueError):
        open_file(target, "w", backup=True)

    assert not target.exists()
    assert not _backup_path(target).exists()


def test_r3_standard_stream_with_backup_raises_value_error(capsys):
    with pytest.raises(ValueError):
        open_file("-", "w", atomic=True, backup=True)

    with pytest.raises(ValueError):
        open_file("-", "w", backup=True)

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def test_r4_lazy_backup_deferred_until_close(tmp_path):
    target = tmp_path / "data.txt"
    target.write_bytes(b"old")
    backup = _backup_path(target)
    backup.write_bytes(b"stale")

    f = open_file(target, "w", lazy=True, atomic=True, backup=True)

    assert target.read_bytes() == b"old"
    assert backup.read_bytes() == b"stale"

    f.write("new")

    assert target.read_bytes() == b"old"
    assert backup.read_bytes() == b"stale"

    f.close()

    assert target.read_bytes() == b"new"
    assert backup.read_bytes() == b"old"


def test_r4_unopened_lazy_file_creates_no_backup(tmp_path):
    target = tmp_path / "data.txt"
    target.write_bytes(b"old")

    with open_file(target, "w", lazy=True, atomic=True, backup=True):
        assert not _backup_path(target).exists()
        assert target.read_bytes() == b"old"

    assert not _backup_path(target).exists()
    assert target.read_bytes() == b"old"


def test_r5_atomic_without_backup_creates_no_backup(tmp_path):
    target = tmp_path / "data.txt"
    target.write_bytes(b"old")

    with open_file(target, "w", atomic=True) as f:
        f.write("new")

    assert target.read_bytes() == b"new"
    assert not _backup_path(target).exists()


def test_r5_atomic_without_backup_leaves_existing_backup_unchanged(tmp_path):
    target = tmp_path / "data.txt"
    target.write_bytes(b"old")
    backup = _backup_path(target)
    backup.write_bytes(b"stale")

    with open_file(target, "w", atomic=True) as f:
        f.write("new")

    assert target.read_bytes() == b"new"
    assert backup.read_bytes() == b"stale"


def test_r6_plain_write_without_backup_creates_no_backup(tmp_path):
    target = tmp_path / "data.txt"
    target.write_bytes(b"old")

    with open_file(target, "w") as f:
        f.write("new")

    assert target.read_bytes() == b"new"
    assert not _backup_path(target).exists()


def test_r6_plain_write_without_backup_leaves_existing_backup_unchanged(tmp_path):
    target = tmp_path / "data.txt"
    target.write_bytes(b"old")
    backup = _backup_path(target)
    backup.write_bytes(b"stale")

    with open_file(target, "w") as f:
        f.write("new")

    assert target.read_bytes() == b"new"
    assert backup.read_bytes() == b"stale"
