from __future__ import annotations

import fcntl
import os
import signal
import time
from collections.abc import Callable

from tg_media_uploader.logging_utils import log
from tg_media_uploader.models import DaemonConfig

STOP = False


def compute_sleep_seconds(
    sleep_mode: str,
    interval: int,
    min_sleep: int,
    loop_started_at: float,
    now: float,
) -> int:
    if sleep_mode == "fixed_start":
        next_start = loop_started_at + interval
        return max(min_sleep, int(next_start - now))
    return max(min_sleep, interval)


def acquire_lock(lock_path: str):
    os.makedirs(os.path.dirname(lock_path), exist_ok=True)
    handle = open(lock_path, "w", encoding="utf-8")
    try:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as exc:
        raise RuntimeError(f"another instance is running ({lock_path})") from exc
    handle.write(str(os.getpid()))
    handle.flush()
    return handle


def _handle_stop(signum, _frame) -> None:
    global STOP
    STOP = True
    log("daemon", f"received signal {signum}, stopping")


def run_daemon(run_once: Callable[[], int], config: DaemonConfig) -> int:
    global STOP
    STOP = False
    signal.signal(signal.SIGTERM, _handle_stop)
    signal.signal(signal.SIGINT, _handle_stop)

    lock_handle = acquire_lock(config.lock_file)
    backoff = 5
    try:
        while not STOP:
            loop_started_at = time.time()
            exit_code = run_once()
            if STOP:
                break
            if exit_code != 0:
                sleep_seconds = min(backoff, config.backoff_max)
                log("daemon", f"run failed, backoff sleep {sleep_seconds}s")
                time.sleep(sleep_seconds)
                backoff = min(backoff * 2, config.backoff_max)
                continue

            backoff = 5
            sleep_seconds = compute_sleep_seconds(
                config.sleep_mode,
                config.loop_interval,
                config.min_sleep,
                loop_started_at,
                time.time(),
            )
            log("daemon", f"sleep {sleep_seconds}s")
            for _ in range(sleep_seconds):
                if STOP:
                    break
                time.sleep(1)
    finally:
        lock_handle.close()
    return 0
