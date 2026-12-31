import sys
import shutil
import inspect
from pathlib import Path

import pytest

from rdiff_trimmer import trimmer
from rdiff_trimmer.rdiff_api import RdiffAPI
from rdiff_trimmer.rdiff_api import Increment
from rdiff_trimmer.trimmer import parse_args_and_call_main

TEST_DATA = Path(__file__).parent / "test_data"


@pytest.mark.parametrize(
    "mode", ["--remove-even", "--one-for-each-month", "--keep-increments"]
)
def test_tmp_dir(mode, tmp_path, monkeypatch):
    source = tmp_path / "source"
    shutil.copytree(TEST_DATA, source)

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


@pytest.mark.parametrize(
    "mode, function_name",
    [("--one-for-each-month", "keep_one_for_each_month"), ("-e", "remove_even")],
)
def test_disable_compression_reaches_mode(mode, function_name, tmp_path, monkeypatch):
    calls = []
    function = getattr(trimmer, function_name)

    def record_call(*args, **kwargs):
        bound = inspect.signature(function).bind(*args, **kwargs)
        bound.apply_defaults()
        calls.append(bound.arguments)

    monkeypatch.setattr(trimmer, function_name, record_call)
    args = ["rdiff_trimmer", "-d", mode, str(tmp_path)]
    monkeypatch.setattr(sys, "argv", args)

    parse_args_and_call_main()

    assert len(calls) == 1
    assert calls[0]["disable_compression"] is True
    if function_name == "keep_one_for_each_month":
        assert calls[0]["all_from_last_3_months"] is True
