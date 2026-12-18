import discord
from discord.ext import commands

class NiewiemCo(commands.cog):
    def __init__(self, bot):
        self.bot = bot

async def setup(bot):
    await bot.add.cog(NiewiemCo)
