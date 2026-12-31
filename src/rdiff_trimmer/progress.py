import sys
from types import TracebackType
from typing import TextIO

BAR_WIDTH = 30
CLEAR_LINE = "\r\x1b[K"


class ProgressBar:
    """
    Progress bar drawn on the last line of the terminal.

    Nothing is written when the stream is not a terminal, so logs and pipes stay
    clean.
    """

    def __init__(self, total: int, stream: TextIO | None = None) -> None:
        self._total = total
        self._done = 0
        self._stream = sys.stderr if stream is None else stream
        self._enabled = total > 0 and self._stream.isatty()

    def __enter__(self) -> "ProgressBar":
        self._draw()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self._write("\n")

    def message(self, *args: object) -> None:
        """
        Print a regular line to stdout and keep the bar below it.
        """
        self._write(CLEAR_LINE)
        print(*args, flush=True)
        self._draw()

    def advance(self) -> None:
        self._done += 1
        self._draw()

    def _draw(self) -> None:
        if not self._enabled:
            return

        filled = BAR_WIDTH * self._done // self._total
        bar = "#" * filled + "." * (BAR_WIDTH - filled)
        percent = 100 * self._done // self._total
        self._write(f"{CLEAR_LINE}[{bar}] {self._done}/{self._total} ({percent}%)")

    def _write(self, text: str) -> None:
        if self._enabled:
            self._stream.write(text)
            self._stream.flush()
