"""Render events into an HTML message for Telegram."""

from datetime import date, datetime
from typing import Any


def _escape(text: str) -> str:
    """Escape HTML special characters for Telegram HTML parse mode."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _fmt_time(dt: datetime) -> str:
    return dt.strftime("%H:%M")


def _fmt_date(d: date) -> str:
    return d.strftime("%Y-%m-%d")


def format_digest(events: list[dict[str, Any]]) -> str:
    all_day = [e for e in events if e["all_day"]]
    timed = [e for e in events if not e["all_day"]]
    timed.sort(key=lambda e: e["start"])

    lines: list[str] = []

    if all_day:
        lines.append("📌 <b>All-day</b>")
        for e in all_day:
            label = e["summary"]
            # Multi-day all-day events: show date range.
            if e["end"] != _add_day(e["start"]):
                label = f"{label} ({_fmt_date(e['start'])} → {_fmt_date(_add_day(e['end'], -1))})"
            lines.append(f"• {_escape(label)}")

    if timed:
        if all_day:
            lines.append("")
        lines.append("🗓️ <b>Today's events</b>")
        for e in timed:
            line = f"{_fmt_time(e['start'])}–{_fmt_time(e['end'])} <b>{_escape(e['summary'])}</b>"
            lines.append(line)
            if e.get("location"):
                lines.append(f"   📍 {_escape(e['location'])}")
            if e.get("meeting_link"):
                lines.append(f"   🔗 {e['meeting_link']}")

    if not events:
        return "📭 No events today."

    return "\n".join(lines)


def _add_day(d: date, offset: int = 1) -> date:
    from datetime import timedelta

    return d + timedelta(days=offset)
