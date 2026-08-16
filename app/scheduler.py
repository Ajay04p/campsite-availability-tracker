import logging

from apscheduler.schedulers.background import BackgroundScheduler

from app import watches
from app.config import WATCH_CHECK_INTERVAL_MINUTES

logger = logging.getLogger("campsite-tracker.scheduler")

_scheduler = BackgroundScheduler()


def _run_check() -> None:
    try:
        notified = watches.check_active_watches()
        logger.info("Watch check complete: %d notification(s) sent", notified)
    except Exception:
        logger.exception("Watch check failed")


def start() -> None:
    _scheduler.add_job(
        _run_check,
        "interval",
        minutes=WATCH_CHECK_INTERVAL_MINUTES,
        id="check_active_watches",
    )
    _scheduler.start()
    logger.info(
        "Scheduler started: checking active watches every %d minute(s)",
        WATCH_CHECK_INTERVAL_MINUTES,
    )


def shutdown() -> None:
    _scheduler.shutdown(wait=False)
