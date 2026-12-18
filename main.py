import discord
from discord.ext import commands
import aiosqlite
import aiohttp
import asyncio
import os
from dotenv import load_dotenv
from datapogodabase import turn_on_table
import logging
load_dotenv()
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents, case_insensitive=True)
bot.remove_command("help")
async def setup_hook():
    bot.db = await aiosqlite.connect("pogoda.db")
    await turn_on_table(bot.db)

    bot.session = aiohttp.ClientSession()

    for filename in os.listdir("./cogsy"):
        if filename.endswith(".py"):
            await bot.load_extension(f"cogsy.{filename[:-3]}")
            print(f"🟢 Załadowano moduł: {filename}")

bot.setup_hook = setup_hook

logger = logging.getLogger("discord")
logger.setLevel(logging.INFO)
handler = logging.FileHandler(filename="discord.log", encoding="utf-8", mode="w")
handler.setFormatter(logging.Formatter('%(asctime)s:%(levelname)s:%(name)s: %(message)s'))
logger.addHandler(handler)

logger_serwera = logging.getLogger("aktywnosc_servera")
logger_serwera.setLevel(logging.INFO)
file_handler = logging.FileHandler(filename="aktywnosc_serwera.log", encoding="utf-8", mode="a")
file_handler.setFormatter(logging.Formatter('%(asctime)s : %(levelname)s : %(message)s'))
logger_serwera.addHandler(file_handler)

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        return
    print(f"❌ [BŁĄD KOMENDY {ctx.command}]: {error}", flush=True)


@bot.event
async def on_ready():
    print(f"🚀 Bot {bot.user} jest gotowy i połączony z bazą danych!")


async def main():
    async with bot:
        try:
            await bot.start(os.getenv("TOKEN"))
        finally:
            if hasattr(bot, 'db'):
                await bot.db.close()
            if hasattr(bot, 'session'):
                await bot.session.close()
            print("🔒 Baza danych i sesja HTTP zostały bezpiecznie zamknięte.")


if __name__ == "__main__":
    asyncio.run(main())