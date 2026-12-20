import os
import sys
import discord
from google import genai

TOKEN = os.environ.get("DISCORD_TOKEN")
KEY = os.environ.get("GEMINI_API_KEY")
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
if not TOKEN or not KEY:
    sys.exit("Missing DISCORD_TOKEN and/or GEMINI_API_KEY")

ai = genai.Client(api_key=KEY)
intents = discord.Intents.default()
intents.message_content = True  # enable "Message Content Intent" in the Developer Portal
bot = discord.Client(intents=intents)
chats = {}  # channel id -> Gemini chat (keeps conversation context)


def split(text, n=1900):
    return [text[i:i + n] for i in range(0, len(text), n)] or ["(empty reply)"]


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}", flush=True)


@bot.event
async def on_message(msg: discord.Message):
    if msg.author.bot:
        return
    mentioned = bot.user in msg.mentions
    if not (mentioned or isinstance(msg.channel, discord.DMChannel)):
        return
    text = msg.content.replace(f"<@{bot.user.id}>", "").replace(f"<@!{bot.user.id}>", "").strip()
    if not text:
        return
    if text.lower() == "!reset":
        chats.pop(msg.channel.id, None)
        await msg.reply("Conversation reset.")
        return
    chat = chats.setdefault(msg.channel.id, ai.aio.chats.create(model=MODEL))
    async with msg.channel.typing():
        try:
            resp = await chat.send_message(text)
            parts = split(resp.text or "")
        except Exception as e:
            print("Gemini error:", e, flush=True)
            parts = ["Sorry, Gemini returned an error."]
    await msg.reply(parts[0])
    for p in parts[1:]:
        await msg.channel.send(p)


bot.run(TOKEN)
