import shutil
import subprocess

from sqlalchemy.orm import Session

from dibbler.lib.pager import pager
from dibbler.lib.syslog import get_syslog_logger

from .helpermenus import Menu

logger = get_syslog_logger()

JOURNALCTL_ARGS = [
    "--no-pager",
    "--quiet",
    "--lines=5000",
    "--output=short-iso",
    "--identifier=dibbler",
]


class JournalMenu(Menu):
    def __init__(self, sql_session: Session) -> None:
        super().__init__("Dibbler syslog", sql_session)

    def _execute(self, **_kwargs) -> None:
        self.print_header()
        journalctl = shutil.which("journalctl")
        if journalctl is None:
            print("journalctl not available...")
            logger.error("JournalMenu: journalctl not found in PATH")
            self.pause()
            return
        result = subprocess.run(  # noqa: S603
            [journalctl, *JOURNALCTL_ARGS],
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            check=False,
        )
        pager(result.stdout, start_at_end=True)
