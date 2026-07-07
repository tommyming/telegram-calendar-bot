"""Send messages to Telegram via the Bot API."""
import logging

import requests

import config

logger = logging.getLogger(__name__)


def send_message(text: str) -> None:
    url = f"{config.TELEGRAM_API_BASE}/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
    resp = requests.post(
        url,
        json={
            "chat_id": config.TELEGRAM_CHAT_ID,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        },
        timeout=15,
    )
    if not resp.ok:
        logger.error(
            "Telegram sendMessage failed: %s %s", resp.status_code, resp.text
        )
        resp.raise_for_status()
