import signal
import threading
import time
from collections.abc import Generator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine
from sqlalchemy.pool import NullPool

from dibbler.lib.check_db_health import check_db_health
from dibbler.lib.syslog import get_syslog_logger

logger = get_syslog_logger()

POLL_INTERVAL_SECONDS = 5

db_online = threading.Event()
db_online.set()

_waiting_for_input = False


class DatabaseOffline(Exception):
    pass


def _on_db_offline_signal(_signum, _frame) -> None:
    if _waiting_for_input:
        raise DatabaseOffline


@contextmanager
def interruptible_by_db_outage() -> Generator[None, None, None]:
    """Wrap things like `input()` with this in a with block"""
    global _waiting_for_input
    try:
        _waiting_for_input = True
        if not db_online.is_set():
            raise DatabaseOffline
        yield
    finally:
        _waiting_for_input = False


def _watch(engine: Engine, main_thread_id: int) -> None:
    while True:
        try:
            check_db_health(engine)
        except Exception as e:
            if db_online.is_set():
                logger.error("Database went offline: %s", e)
                db_online.clear()
                signal.pthread_kill(main_thread_id, signal.SIGUSR1)
        else:
            if not db_online.is_set():
                logger.info("Database is back online!")
                db_online.set()
        time.sleep(POLL_INTERVAL_SECONDS)


def start_db_watchdog(engine: Engine) -> None:
    watch_engine = create_engine(engine.url, poolclass=NullPool)
    signal.signal(signal.SIGUSR1, _on_db_offline_signal)
    threading.Thread(
        target=_watch,
        args=(watch_engine, threading.main_thread().ident),
        name="db-watchdog",
        daemon=True,
    ).start()
