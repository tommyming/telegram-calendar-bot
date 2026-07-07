"""Entry point: configure logging and start the blocking scheduler."""
import logging

from scheduler import build_scheduler


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    scheduler = build_scheduler()
    logging.getLogger(__name__).info(
        "Starting scheduler; next fire at configured time in %s.",
        scheduler.timezone,
    )
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        pass


if __name__ == "__main__":
    main()
