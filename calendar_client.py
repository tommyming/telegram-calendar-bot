"""Fetch today's events from the configured Google Calendar."""

import logging
from datetime import datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from google.oauth2 import service_account
from googleapiclient.discovery import build

import config

logger = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]


def _credentials():
    return service_account.Credentials.from_service_account_file(
        config.GOOGLE_SERVICE_ACCOUNT_JSON, scopes=SCOPES
    )


def _today_window(tz: ZoneInfo) -> tuple[datetime, datetime]:
    """Return (start, end) datetimes for the local day [00:00, 24:00) in UTC."""
    now = datetime.now(tz)
    start_local = datetime.combine(now.date(), time.min, tzinfo=tz)
    end_local = start_local + timedelta(days=1)
    return start_local.astimezone(ZoneInfo("UTC")), end_local.astimezone(
        ZoneInfo("UTC")
    )


def fetch_todays_events() -> list[dict[str, Any]]:
    """Return today's non-declined events (sorted by start time).

    Each event dict has: summary, start (datetime|date), end (datetime|date),
    all_day (bool), location (str|None), meeting_link (str|None).
    """
    tz = ZoneInfo(config.TIMEZONE)
    time_min, time_max = _today_window(tz)

    service = build("calendar", "v3", credentials=_credentials(), cache_discovery=False)

    # Page through all results.
    events: list[dict] = []
    page_token = None
    while True:
        resp = (
            service.events()
            .list(
                calendarId=config.GOOGLE_CALENDAR_ID,
                timeMin=time_min.isoformat(),
                timeMax=time_max.isoformat(),
                singleEvents=True,
                orderBy="startTime",
                pageToken=page_token,
            )
            .execute()
        )
        events.extend(resp.get("items", []))
        page_token = resp.get("nextPageToken")
        if not page_token:
            break

    return [_normalize(e, tz) for e in events if not _is_declined(e)]


def _is_declined(event: dict[str, Any]) -> bool:
    """True if the primary calendar user declined the event."""
    attendees = event.get("attendees") or []
    for a in attendees:
        if a.get("self"):
            return a.get("responseStatus") == "declined"
    return False


def _parse_when(when: dict[str, Any], tz: ZoneInfo, all_day: bool):
    """Parse a Google 'start'/'end' dict into a localized datetime or date."""
    if all_day:
        return datetime.fromisoformat(when["date"]).date()
    return datetime.fromisoformat(when["dateTime"]).astimezone(tz)


def _extract_meeting_link(event: dict[str, Any]) -> str | None:
    entry_points = (event.get("conferenceData") or {}).get("entryPoints") or []
    for ep in entry_points:
        if ep.get("entryPointType") in ("video", "more"):
            return ep.get("uri")
    # Fallback: detect a URL in the description or location (Meet/Zoom/Teams).
    for field in ("location", "description"):
        text = event.get(field) or ""
        for needle in ("meet.google.com", "zoom.us", "teams.microsoft.com"):
            if needle in text:
                # Crude URL extraction.
                for tok in text.split():
                    if tok.startswith("http://") or tok.startswith("https://"):
                        return tok
                    if needle in tok:
                        return f"https://{tok}" if "://" not in tok else tok
    return None


def _normalize(event: dict[str, Any], tz: ZoneInfo) -> dict[str, Any]:
    start_raw = event.get("start", {})
    end_raw = event.get("end", {})
    all_day = "date" in start_raw and "dateTime" not in start_raw

    return {
        "summary": event.get("summary") or "(no title)",
        "start": _parse_when(start_raw, tz, all_day),
        "end": _parse_when(end_raw, tz, all_day),
        "all_day": all_day,
        "location": event.get("location"),
        "meeting_link": _extract_meeting_link(event),
    }
