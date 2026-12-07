"""Background poller so retries survive after the request that saved the form."""

from __future__ import annotations

import logging
import threading

from app.services.form_webhook.delivery import deliver_outbox_once

logger = logging.getLogger(__name__)

POLL_SECONDS = 15
_stop: threading.Event | None = None


def start_worker() -> threading.Event:
    global _stop
    if _stop is not None:
        return _stop
    stop = threading.Event()
    thread = threading.Thread(target=_loop, args=(stop,), name="form-webhook", daemon=True)
    thread.start()
    _stop = stop
    return stop


def stop_worker(stop: threading.Event | None = None) -> None:
    global _stop
    event = stop or _stop
    if event is not None:
        event.set()
    _stop = None


def _loop(stop: threading.Event) -> None:
    while not stop.is_set():
        try:
            deliver_outbox_once()
        except Exception as exc:
            logger.warning("form webhook poll failed: %s", type(exc).__name__)
        stop.wait(POLL_SECONDS)
