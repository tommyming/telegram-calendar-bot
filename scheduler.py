"""APScheduler wiring: register the daily digest job at SCHEDULE_HOUR HKT."""
import logging

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

import config
from calendar_client import fetch_todays_events
from formatter import format_digest
from notifier import send_message

logger = logging.getLogger(__name__)


def run_digest() -> None:
    """Fetch today's events, format, and send. Logs on any failure (silent to Telegram)."""
    try:
        events = fetch_todays_events()
        message = format_digest(events)
        send_message(message)
        logger.info("Digest sent (%d events).", len(events))
    except Exception:
        # Silent failure: log only, no Telegram notification.
        logger.exception("Digest run failed.")


def build_scheduler() -> BlockingScheduler:
    scheduler = BlockingScheduler(timezone=config.TIMEZONE)
    scheduler.add_job(
        run_digest,
        CronTrigger(
            hour=config.SCHEDULE_HOUR,
            minute=config.SCHEDULE_MINUTE,
            timezone=config.TIMEZONE,
        ),
        id="daily_digest",
        max_instances=1,
        coalesce=True,
    )
    return scheduler
