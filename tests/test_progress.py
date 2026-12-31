import io
import sys

import pytest

from rdiff_trimmer.progress import ProgressBar
from rdiff_trimmer.rdiff_api import Increment
from rdiff_trimmer.rdiff_api import RdiffAPI


class FakeTerminal(io.StringIO):
    def isatty(self):
        return True


@pytest.fixture
def fake_rdiff(monkeypatch):
    monkeypatch.setattr(RdiffAPI, "restore", lambda self, path, time: None)
    monkeypatch.setattr(RdiffAPI, "add_increment", lambda self, path, time: None)


def test_bar_in_terminal(fake_rdiff, tmp_path, monkeypatch, capsys):
    terminal = FakeTerminal()
    monkeypatch.setattr(sys, "stderr", terminal)

    # an iterator, because restore_into() accepts any iterable
    increments = iter([Increment(2), Increment(1)])
    RdiffAPI(tmp_path / "in").restore_into(tmp_path / "out", increments)

    drawn = terminal.getvalue()
    assert "[" + "." * 30 + "] 0/2 (0%)" in drawn
    assert "[" + "#" * 15 + "." * 15 + "] 1/2 (50%)" in drawn
    assert drawn.endswith("[" + "#" * 30 + "] 2/2 (100%)\n")
    assert capsys.readouterr().out == "Restoring 1\nRestoring 2\n"


def test_no_bar_outside_of_terminal(fake_rdiff, tmp_path, capsys):
    RdiffAPI(tmp_path / "in").restore_into(tmp_path / "out", [Increment(1)])

    captured = capsys.readouterr()
    assert captured.out == "Restoring 1\n"
    assert captured.err == ""


def test_no_bar_for_empty_list():
    terminal = FakeTerminal()

    with ProgressBar(0, terminal):
        pass

    assert terminal.getvalue() == ""


def test_error_starts_on_new_line():
    terminal = FakeTerminal()

    with pytest.raises(RuntimeError):
        with ProgressBar(2, terminal) as progress:
            progress.advance()
            raise RuntimeError("restore failed")

    assert terminal.getvalue().endswith("1/2 (50%)\n")
