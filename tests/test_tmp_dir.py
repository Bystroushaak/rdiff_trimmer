import shutil
import sys
from pathlib import Path

import pytest

from rdiff_trimmer.rdiff_api import Increment, RdiffAPI
from rdiff_trimmer.trimmer import parse_args_and_call_main


@pytest.mark.parametrize(
    "mode", ["--remove-even", "--one-for-each-month", "--keep-increments"]
)
def test_tmp_dir(mode, tmp_path, monkeypatch):
    source = tmp_path / "source"
    shutil.copytree(Path(__file__).parent / "test_data", source)
    base = tmp_path / "scratch space"
    base.mkdir()
    existing = base / "keep.txt"
    existing.write_text("1524336818\n")
    args = ["rdiff_trimmer", "--tmp-dir", str(base), mode]
    if mode == "--keep-increments":
        args.append(str(existing))
    output = tmp_path / "out"
    monkeypatch.setattr(sys, "argv", args + [str(source), str(output)])
    restore = RdiffAPI.restore

    def check_restore(self, path, time):
        assert Path(path).parent == base
        assert not list(Path(path).iterdir())
        restore(self, path, time)

    monkeypatch.setattr(RdiffAPI, "restore", check_restore)
    parse_args_and_call_main()

    assert (output / "content").is_file()
    assert list(base.iterdir()) == [existing]
    assert existing.read_text() == "1524336818\n"


def test_tmp_dir_cleanup_on_error(tmp_path, monkeypatch):
    base = tmp_path / "scratch"
    base.mkdir()

    def fail_restore(self, path, time):
        (Path(path) / "partial").touch()
        raise RuntimeError("restore failed")

    monkeypatch.setattr(RdiffAPI, "restore", fail_restore)
    api = RdiffAPI(tmp_path / "source", tmp_dir=base)
    with pytest.raises(RuntimeError, match="restore failed"):
        api.restore_into(tmp_path / "out", [Increment(1524336818)])

    assert list(base.iterdir()) == []


def test_invalid_tmp_dir(tmp_path, monkeypatch, capsys):
    invalid = tmp_path / "file"
    invalid.touch()
    args = ["rdiff_trimmer", "-e", "--tmp-dir", str(invalid), str(tmp_path)]
    monkeypatch.setattr(sys, "argv", args)
    with pytest.raises(SystemExit) as exc:
        parse_args_and_call_main()
    assert exc.value.code == 2
    assert str(invalid) in capsys.readouterr().err
    assert invalid.is_file()
