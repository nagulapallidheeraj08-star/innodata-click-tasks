import os
import stat
from pathlib import Path

import pytest


def test_r1_import_and_write(tmp_path):
    from click.utils import open_file_with_backup

    target = tmp_path / "out.txt"
    stream = open_file_with_backup(str(target), mode="w")
    stream.write("new contents")
    stream.close()

    assert target.read_text() == "new contents"


def test_r1_pathlike_filename_and_default_mode(tmp_path):
    from click.utils import open_file_with_backup

    target = tmp_path / "out.txt"
    with open_file_with_backup(target) as stream:
        stream.write("pathlike")

    assert target.read_text() == "pathlike"


def test_r1_encoding_parameter_is_honored(tmp_path):
    from click.utils import open_file_with_backup

    target = tmp_path / "out.txt"
    with open_file_with_backup(target, encoding="utf-16") as stream:
        stream.write("héllo")

    assert target.read_text(encoding="utf-16") == "héllo"


def test_r1_binary_write_mode(tmp_path):
    from click.utils import open_file_with_backup

    target = tmp_path / "out.bin"
    with open_file_with_backup(target, mode="wb") as stream:
        stream.write(b"\x00click")

    assert target.read_bytes() == b"\x00click"


@pytest.mark.parametrize("mode", ["r", "rb", "a", "ab", "a+"])
def test_r1_read_only_and_append_modes_raise_value_error(tmp_path, mode):
    from click.utils import open_file_with_backup

    with pytest.raises(ValueError):
        open_file_with_backup(tmp_path / "out.txt", mode=mode)


def test_r1_filesystem_errors_propagate_as_oserror(tmp_path):
    from click.utils import open_file_with_backup

    target = tmp_path / "missing" / "out.txt"

    with pytest.raises(OSError):
        with open_file_with_backup(target) as stream:
            stream.write("content")


def test_r2_existing_file_backup_content_and_mode(tmp_path):
    from click.utils import open_file_with_backup

    target = tmp_path / "out.txt"
    target.write_text("original")
    os.chmod(target, 0o640)
    original_mode = stat.S_IMODE(target.stat().st_mode)

    with open_file_with_backup(target, mode="w") as stream:
        stream.write("replacement")

    backup = Path(str(target) + ".bak")
    assert target.read_text() == "replacement"
    assert backup.read_text() == "original"
    assert stat.S_IMODE(backup.stat().st_mode) == original_mode


def test_r2_existing_backup_is_overwritten_with_original(tmp_path):
    from click.utils import open_file_with_backup

    target = tmp_path / "out.txt"
    target.write_text("original")
    os.chmod(target, 0o600)
    original_mode = stat.S_IMODE(target.stat().st_mode)

    backup = Path(str(target) + ".bak")
    backup.write_text("stale")
    os.chmod(backup, 0o644)

    with open_file_with_backup(target) as stream:
        stream.write("new")

    assert target.read_text() == "new"
    assert backup.read_text() == "original"
    assert stat.S_IMODE(backup.stat().st_mode) == original_mode


def test_r3_missing_target_creates_no_backup(tmp_path):
    from click.utils import open_file_with_backup

    target = tmp_path / "out.txt"

    with open_file_with_backup(target) as stream:
        stream.write("created")

    assert target.read_text() == "created"
    assert not Path(str(target) + ".bak").exists()


def test_r3_dash_filename_does_not_create_backup(tmp_path, monkeypatch):
    from click.utils import open_file_with_backup

    monkeypatch.chdir(tmp_path)
    dash_file = Path("-")
    dash_file.write_text("keep")

    with open_file_with_backup("-", mode="w") as stream:
        stream.write("not a file")

    assert dash_file.read_text() == "keep"
    assert not Path("-.bak").exists()


def test_r4_custom_backup_suffix(tmp_path):
    from click.utils import open_file_with_backup

    target = tmp_path / "out.txt"
    target.write_text("original")

    with open_file_with_backup(target, backup_suffix=".orig") as stream:
        stream.write("updated")

    custom_backup = Path(str(target) + ".orig")
    default_backup = Path(str(target) + ".bak")
    assert target.read_text() == "updated"
    assert custom_backup.read_text() == "original"
    assert not default_backup.exists()


def test_r5_empty_suffix_raises_and_preserves_target(tmp_path):
    from click.utils import open_file_with_backup

    target = tmp_path / "out.txt"
    target.write_text("keep")
    os.chmod(target, 0o604)
    original_mode = stat.S_IMODE(target.stat().st_mode)

    with pytest.raises(ValueError):
        open_file_with_backup(target, backup_suffix="")

    assert target.exists()
    assert target.read_text() == "keep"
    assert stat.S_IMODE(target.stat().st_mode) == original_mode


def test_r5_empty_suffix_checked_before_filesystem_access(tmp_path):
    from click.utils import open_file_with_backup

    target = tmp_path / "missing" / "out.txt"

    with pytest.raises(ValueError):
        open_file_with_backup(target, backup_suffix="")

    assert not target.exists()
    assert not target.parent.exists()


def test_r6_open_file_atomic_has_no_backup(tmp_path):
    from click.utils import open_file

    target = tmp_path / "out.txt"
    target.write_text("old")

    with open_file(target, mode="w", atomic=True) as stream:
        stream.write("new")

    assert target.read_text() == "new"
    assert not Path(str(target) + ".bak").exists()
