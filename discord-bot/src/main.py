import asyncio
from typing import Optional

import uvicorn
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
import discord
from discord.ext import commands

from .config import Settings


# ---------- FastAPI models ----------
class ApplicationPayload(BaseModel):
  discord_id: str = Field(..., description="Discord user ID to DM")
  status: str = Field(..., pattern="^(accepted|denied)$")
  application_id: str
  reviewer: Optional[str] = None
  notes: Optional[str] = None


class CertificatePayload(BaseModel):
  discord_id: str = Field(..., description="Discord user ID to DM")
  certificate_id: str
  course_name: str
  student_name: str
  completion_date: Optional[str] = None
  valid_until: Optional[str] = None
  registry_number: Optional[str] = None
  link: Optional[str] = None


# ---------- Bot setup ----------
intents = discord.Intents.default()
intents.members = True
intents.message_content = False  # not needed for this bot

bot = commands.Bot(command_prefix="!", intents=intents)
app = FastAPI(title="Oakridge Discord Notifier", version="1.0.0")


def build_footer() -> discord.Embed:
  # placeholder to keep footer text consistent; returned as dummy to type-hint usage
  return discord.Embed()


async def send_log(channel_id: Optional[int], embed: discord.Embed):
  """Send an embed to a log channel if configured."""
  if not channel_id:
    return
  channel = bot.get_channel(channel_id)
  if channel is None:
    try:
      channel = await bot.fetch_channel(channel_id)
    except Exception as e:
      print(f"[log] Unable to fetch channel {channel_id}: {e}")
      return
  try:
    await channel.send(embed=embed)
  except Exception as e:
    print(f"[log] Failed to send log to channel {channel_id}: {e}")


async def send_dm(discord_id: str, embed: discord.Embed) -> bool:
  """DM a user by Discord ID. Returns True on success."""
  try:
    user = await bot.fetch_user(int(discord_id))
    await user.send(embed=embed)
    return True
  except Exception as e:
    print(f"[dm] Failed to DM {discord_id}: {e}")
    return False


def verify_api_key(x_api_key: str = Header(None)):
  if x_api_key != Settings.API_KEY:
    raise HTTPException(status_code=401, detail="Invalid API key")


@app.post("/notify/application", dependencies=[Depends(verify_api_key)])
async def notify_application(payload: ApplicationPayload):
  status_title = "Application Accepted ✅" if payload.status == "accepted" else "Application Denied ❌"
  color = 0x00FF00 if payload.status == "accepted" else 0xFF0000
  embed = discord.Embed(
    title=status_title,
    color=color
  )
  embed.add_field(name="Application ID", value=payload.application_id, inline=True)
  embed.add_field(name="Status", value=payload.status.capitalize(), inline=True)
  if payload.reviewer:
    embed.add_field(name="Reviewed By", value=payload.reviewer, inline=True)
  if payload.notes:
    embed.add_field(name="Notes", value=payload.notes[:1000], inline=False)
  embed.timestamp = discord.utils.utcnow()

  dm_sent = await send_dm(payload.discord_id, embed)

  log_embed = discord.Embed(
    title="Application Decision Logged",
    description=f"DM sent: {'✅' if dm_sent else '⚠️'}",
    color=color
  )
  log_embed.add_field(name="User ID", value=payload.discord_id, inline=True)
  log_embed.add_field(name="Application ID", value=payload.application_id, inline=True)
  log_embed.add_field(name="Status", value=payload.status.capitalize(), inline=True)
  if payload.reviewer:
    log_embed.add_field(name="Reviewed By", value=payload.reviewer, inline=True)
  if payload.notes:
    log_embed.add_field(name="Notes", value=payload.notes[:1000], inline=False)
  log_embed.add_field(name="DM Result", value="Sent" if dm_sent else "Failed", inline=True)
  log_embed.timestamp = discord.utils.utcnow()
  await send_log(Settings.APPLICATION_LOG_CHANNEL_ID, log_embed)
  await send_log(Settings.STAFF_LOG_CHANNEL_ID, log_embed)
  return {"ok": True, "dm_sent": dm_sent}


@app.post("/notify/certificate", dependencies=[Depends(verify_api_key)])
async def notify_certificate(payload: CertificatePayload):
  embed = discord.Embed(
    title="Certificate Earned 🏆",
    description="Congratulations! You've earned a new certificate.",
    color=0xEAC66D
  )
  embed.add_field(name="Student", value=payload.student_name, inline=True)
  embed.add_field(name="Course", value=payload.course_name, inline=True)
  embed.add_field(name="Certificate ID", value=payload.certificate_id, inline=False)
  if payload.registry_number:
    embed.add_field(name="Registry #", value=payload.registry_number, inline=True)
  if payload.completion_date:
    embed.add_field(name="Completed", value=payload.completion_date, inline=True)
  if payload.valid_until:
    embed.add_field(name="Valid Until", value=payload.valid_until, inline=True)
  if payload.link:
    embed.add_field(name="Verify", value=payload.link, inline=False)
  embed.timestamp = discord.utils.utcnow()

  dm_sent = await send_dm(payload.discord_id, embed)

  log_embed = discord.Embed(
    title="Certificate Logged",
    description=f"DM sent: {'✅' if dm_sent else '⚠️'}",
    color=0xEAC66D
  )
  log_embed.add_field(name="User ID", value=payload.discord_id, inline=True)
  log_embed.add_field(name="Certificate ID", value=payload.certificate_id, inline=True)
  log_embed.add_field(name="Course", value=payload.course_name, inline=True)
  if payload.registry_number:
    log_embed.add_field(name="Registry #", value=payload.registry_number, inline=True)
  if payload.completion_date:
    log_embed.add_field(name="Completed", value=payload.completion_date, inline=True)
  log_embed.add_field(name="DM Result", value="Sent" if dm_sent else "Failed", inline=True)
  log_embed.timestamp = discord.utils.utcnow()
  await send_log(Settings.CERTIFICATE_LOG_CHANNEL_ID, log_embed)
  await send_log(Settings.STAFF_LOG_CHANNEL_ID, log_embed)
  return {"ok": True, "dm_sent": dm_sent}


@bot.event
async def on_ready():
  print(f"[bot] Logged in as {bot.user} (ID: {bot.user.id})")
  # Start API server once
  if not hasattr(bot, "api_server_started"):
    bot.api_server_started = True
    bot.loop.create_task(start_api_server())


async def start_api_server():
  """Run FastAPI inside the bot loop."""
  config = uvicorn.Config(app, host=Settings.HOST, port=Settings.PORT, log_level="info")
  server = uvicorn.Server(config)
  print(f"[api] Starting HTTP server on {Settings.HOST}:{Settings.PORT}")
  await server.serve()


def main():
  Settings.validate()
  bot.run(Settings.DISCORD_BOT_TOKEN)


if __name__ == "__main__":
  main()
