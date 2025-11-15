import os
from dotenv import load_dotenv

load_dotenv()


def env_int(name: str) -> int | None:
  value = os.getenv(name)
  try:
    return int(value) if value else None
  except ValueError:
    return None


class Settings:
  DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN", "").strip()
  API_KEY = os.getenv("API_KEY", "").strip()
  HOST = os.getenv("HOST", "0.0.0.0")
  PORT = int(os.getenv("PORT", "8000"))

  GUILD_ID = env_int("GUILD_ID")
  APPLICATION_LOG_CHANNEL_ID = env_int("APPLICATION_LOG_CHANNEL_ID")
  STAFF_LOG_CHANNEL_ID = env_int("STAFF_LOG_CHANNEL_ID")
  CERTIFICATE_LOG_CHANNEL_ID = env_int("CERTIFICATE_LOG_CHANNEL_ID")

  @staticmethod
  def validate():
    missing = []
    if not Settings.DISCORD_BOT_TOKEN:
      missing.append("DISCORD_BOT_TOKEN")
    if not Settings.API_KEY:
      missing.append("API_KEY")
    if missing:
      raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")

