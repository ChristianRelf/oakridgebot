# Discord Notification Bot

Small `discord.py` bot that:
- Receives webhooks for application decisions and certificate issuance
- DMs the target user with the decision/certificate info
- Logs events to dedicated channels (optional)

The bot is independent of the main app; run it from this folder.

## Setup

1) Create and invite a Discord bot to your server. Give it the `MESSAGE_CONTENT` intent (not strictly required here, but useful) and permissions to DM members and post in the log channels you choose.
2) Copy `.env.example` to `.env` and fill in:
   - `DISCORD_BOT_TOKEN` – your bot token
   - `API_KEY` – shared secret the main app will send in `X-API-KEY`
   - `GUILD_ID` – (optional) server ID to restrict DM attempts
   - `APPLICATION_LOG_CHANNEL_ID`, `STAFF_LOG_CHANNEL_ID`, `CERTIFICATE_LOG_CHANNEL_ID` – channel IDs for logging (optional)
3) Install deps (Python 3.11+):
   ```bash
   pip install -r requirements.txt
   ```
4) Run the bot:
   ```bash
   python -m src.main
   ```

The bot starts an HTTP server on `0.0.0.0:8000` (configurable) for incoming webhooks.

## Webhook contracts

Headers: `X-API-KEY: <API_KEY>`

### Application decision
POST `/notify/application`
```json
{
  "discord_id": "123456789012345678",
  "status": "accepted",           // or "denied"
  "application_id": "abc123",
  "notes": "Optional reviewer notes",
  "reviewer": "StaffMemberName"
}
```

### Certificate issued
POST `/notify/certificate`
```json
{
  "discord_id": "123456789012345678",
  "certificate_id": "OOG-XXXX-YYYY-ZZZZ",
  "course_name": "Course Title",
  "student_name": "Display Name",
  "completion_date": "2024-06-01T00:00:00Z",
  "valid_until": "2025-06-01T00:00:00Z",
  "registry_number": "REG-...",
  "link": "https://your-site/verify/OOG-XXXX-YYYY-ZZZZ"
}
```

## Notes
- Logging channels are optional; if their IDs are missing, logging is skipped.
- DM failures (e.g., user has DMs closed) are logged to stdout and the log channel if available.
- The `log-on` folder and subfolders are placeholders if you want to write log files; the current bot logs to Discord channels only.
