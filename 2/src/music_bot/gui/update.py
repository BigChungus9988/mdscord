"""Asks GitHub in the background whether a newer version of the code is there."""

import threading

from PySide6.QtCore import QObject, Signal

from ..core import version


class UpdateChecker(QObject):
    """`finished` carries (newest commit or None, error text or None), on the window's thread."""

    finished = Signal(object, object)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._busy = False

    @property
    def busy(self) -> bool:
        return self._busy

    def check(self, repo: str, branch: str) -> bool:
        """Start a check; False if one is already running."""
        if self._busy:
            return False
        self._busy = True
        threading.Thread(target=self._run, args=(repo, branch), daemon=True).start()
        return True

    def _run(self, repo: str, branch: str) -> None:
        latest: str | None = None
        error: str | None = None
        try:
            latest = version.latest_commit(repo, branch)
        except Exception as e:
            error = version.describe_check_error(e)
        self._busy = False
        self.finished.emit(latest, error)
