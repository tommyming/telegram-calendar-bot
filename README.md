# Telegram Calendar Bot

A single-user bot that reads one Google Calendar and posts a daily digest of the day's events to a Telegram group chat at 9 AM HKT.

## Setup

### 1. Create a Google Service Account

1. Go to the [Google Cloud Console](https://console.cloud.google.com/), create (or pick) a project.
2. **APIs & Services → Library →** enable **Google Calendar API**.
3. **APIs & Services → Credentials → Create credentials → Service account.**
4. Give it a name; no project role needed.
5. Open the service account → **Keys → Add key → Create new key → JSON.** Download the JSON file.
6. Copy it onto the Pi (e.g. `~/.config/telegram-calendar-bot/service-account.json`).
7. Note the service account email (looks like `bot-name@project-id.iam.gserviceaccount.com`).
8. In Google Calendar, **share your primary calendar with that email** (Settings → share with specific people → "Make all changes and manage sharing" or "See all event details").

### 2. Create a Telegram bot

1. Talk to [@BotFather](https://t.me/BotFather) → `/newbot` → save the bot token.
2. Invite the bot to your group.
3. Send a message in the group, then open:
   ```
   https://api.telegram.org/bot<TOKEN>/getUpdates
   ```
   Find `"chat":{"id": -1001234567890, ...}` — that's your `TELEGRAM_CHAT_ID`.

### 3. Configure `.env`

```sh
cp .env.example .env
# Edit .env:
#   TELEGRAM_BOT_TOKEN=...
#   TELEGRAM_CHAT_ID=-100...
#   GOOGLE_SERVICE_ACCOUNT_JSON=/absolute/path/to/service-account.json
#   GOOGLE_CALENDAR_ID=your-email@gmail.com
```

### 4. Install

On the Pi:

```sh
cd telegram-calendar-bot
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

### 5. Smoke test (one-shot)

Send a digest manually without waiting for 9 AM:

```sh
.venv/bin/python -c "from scheduler import run_digest; run_digest()"
```

Check the group — you should see a digest (or `📭 No events today.`).

### 6. Install as a systemd service

```sh
sudo cp systemd/telegram-calendar-bot.service /etc/systemd/system/
# Edit the unit file: replace REPLACE_WITH_YOUR_USERNAME with your username
# and confirm paths to WorkingDirectory, EnvironmentFile, and ExecStart.
sudo systemctl daemon-reload
sudo systemctl enable --now telegram-calendar-bot
```

### 7. Verify it's running

```sh
systemctl status telegram-calendar-bot
journalctl -u telegram-calendar-bot -f
```

## Configuration

All settings come from `.env` (see `.env.example`). Non-secret defaults live in `config.py`.

| Variable                    | Description                                |
| --------------------------- | ------------------------------------------ |
| `TELEGRAM_BOT_TOKEN`        | Bot token from BotFather                   |
| `TELEGRAM_CHAT_ID`          | Numeric ID of the destination group        |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | Absolute path to the service account JSON |
| `GOOGLE_CALENDAR_ID`        | Your primary calendar email (`you@gmail.com`) |
| `SCHEDULE_HOUR`             | Hour to fire (default `9`)                 |
| `SCHEDULE_MINUTE`           | Minute to fire (default `0`)               |
| `TIMEZONE`                  | IANA zone (default `Asia/Hong_Kong`)       |

## Behavior

- At `SCHEDULE_HOUR:SCHEDULE_MINUTE` in `TIMEZONE` every day, the bot fetches events whose start falls within that local day (00:00–23:59).
- Declined events are filtered out.
- Recurring events are expanded (`singleEvents=True`).
- All-day events are listed at the top under "📌 All-day", timed events below under "🗓️ Today's events", sorted by start time. Times are 24-hour, in `TIMEZONE`.
- Empty day → `📭 No events today.`
- **Failures are silent** — they're logged to journald only. If the bot stops posting, check `journalctl -u telegram-calendar-bot`.

## Layout

```
.
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
├── config.py          # loads .env, exposes settings
├── calendar_client.py # auth + fetch today's events
├── formatter.py       # events → HTML message
├── notifier.py        # send message to Telegram
├── scheduler.py       # APScheduler cron at SCHEDULE_HOUR
├── main.py            # entry point
└── systemd/telegram-calendar-bot.service
```
