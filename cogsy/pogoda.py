import discord
import asyncio
import random
import os
from discord.ext import commands, tasks
from google import genai
from datetime import datetime
from zoneinfo import ZoneInfo

POLISH_TIMEZONE = ZoneInfo("Europe/Warsaw")
from datapogodabase import (
    get_current_weather, set_current_weather,
    get_all_weather_channels, last_time_weather_updated, set_raports_channel
)

from config import WEATHER_EFFECTS

ai_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


async def generate_ai_text(prompt: str) -> str:
    ilosc_znakow = len(prompt)
    szacowane_tokeny = ilosc_znakow // 4
    print(f"📡 WYSYŁAM PROMPT | Znaków: {ilosc_znakow} | Szacowane tokeny: ~{szacowane_tokeny}")

    for attempt in range(3):
        try:
            response = await ai_client.aio.models.generate_content(
                model='gemini-flash-lite-latest',
                contents=prompt,
            )

            # --- 2. DOKŁADNE DANE ZWRÓCONE PRZEZ GOOGLE ---
            if response.usage_metadata:
                zuzyte_tokeny = response.usage_metadata.total_token_count
                print(f"✅ SUKCES | Faktycznie zużyto tokenów (prompt + odpowiedź): {zuzyte_tokeny}")

            return response.text
        except Exception as e:
            print(f"⚠️ Próba {attempt + 1}/3 nie powiodła się: {e}")
            await asyncio.sleep(2)

    return None


class PogodaCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.weather_cycle.start()

    def cog_unload(self):
        self.weather_cycle.cancel()

    @tasks.loop(minutes=1)
    async def weather_cycle(self):
        now_pl = datetime.now(POLISH_TIMEZONE)

        target_hours = [0, 4, 8, 12, 16, 20, 24]

        current_hour = 0 if now_pl.hour == 24 else now_pl.hour

        if current_hour in target_hours:
            last_updated_timestamp = await last_time_weather_updated(self.bot.db)
            last_updated_dt = datetime.fromtimestamp(last_updated_timestamp, POLISH_TIMEZONE)


            if (last_updated_dt.year == now_pl.year and
                    last_updated_dt.month == now_pl.month and
                    last_updated_dt.day == now_pl.day and
                    last_updated_dt.hour == current_hour):
                return
            current_weather = await get_current_weather(self.bot.db)
            available_weathers = [w for w in WEATHER_EFFECTS.keys() if w != current_weather]
            if not available_weathers:
                return
            new_weather = random.choice(available_weathers)

            await set_current_weather(self.bot.db, new_weather)

            prompt = f"""
                Jesteś cynicznym Głównym Analitykiem na serwerze Discord.
                Właśnie zmieniła się pogoda na: {new_weather}.
                Napisz krótki, złośliwy komunikat (max 3 zdania) do graczy.
                """

            ai_answer = "Analityk jest zajęty liczeniem strat. Pracujcie dalej."
            try:
                res = await generate_ai_text(prompt)
                if res:
                    ai_answer = res
            except Exception as e:
                print(f"❌ [POGODA] Błąd Gemini API: {e}.")

            effects = WEATHER_EFFECTS.get(new_weather, {})
            processed = [
                (job_name, round((mult - 1.0) * 100))
                for job_name, mult in effects.items()
            ]
            sorted_effects = sorted(processed, key=lambda x: (-x[1], x[0]))

            effects_text = ""
            for job_name, percent in sorted_effects:
                format_str = f"🟢 **+{percent}%**" if percent > 0 else (
                    f"🔴 **{percent}%**" if percent < 0 else "⚪ **0%**")
                clean_job_name = job_name.replace("_", " ").title()
                effects_text += f"• **{clean_job_name}**: {format_str}\n"

            best_job = sorted_effects[0][0].replace("_", " ").title()

            embed = discord.Embed(
                title=f"🌍 Raport Rynkowy: {new_weather}",
                description=f"**Komentarz Głównego Analityka:**\n*{ai_answer}*\n\nNajwięcej zyskuje dzisiaj: 🏆 **{best_job}** (+{sorted_effects[0][1]}%)!",
                color=discord.Color.gold()
            )
            embed.add_field(name="📊 Wpływ na zarobki", value=effects_text, inline=False)

            list_of_channels = await get_all_weather_channels(self.bot.db)
            print(f"🌍 [POGODA] Znalezione kanały w bazie: {list_of_channels}")

            for channel_id in list_of_channels:
                if not channel_id:
                    continue
                try:
                    channel = self.bot.get_channel(channel_id) or await self.bot.fetch_channel(channel_id)
                    if channel:
                        await channel.send(embed=embed)
                        print(f"✅ [POGODA] Wysłano raport na kanał {channel.id}")
                    else:
                        print(f"⚠️ [POGODA] Nie znaleziono kanału o ID: {channel_id}")
                except Exception as e:
                    print(f"❌ [POGODA] Błąd wysyłania na kanał {channel_id}: {e}")

    @weather_cycle.before_loop
    async def before_loop(self):
        await self.bot.wait_until_ready()

    @commands.command(name="pogodawirtualna", aliases=["pogodagame", "pw"])
    async def pogodawirtualna(self, ctx):
        current_weather = await get_current_weather(self.bot.db)
        effects = WEATHER_EFFECTS.get(current_weather, {})
        if not effects:
            await ctx.send("❌ Brak danych o pogodzie.")
            return

        processed = [
            (job_name, round((mult - 1.0) * 100))
            for job_name, mult in effects.items()
        ]

        sorted_effects = sorted(processed, key=lambda x: (-x[1], x[0]))

        effects_text = ""
        for job_name, percent in sorted_effects:
            if percent > 0:
                format_str = f"🟢 **+{percent}%**"
            elif percent < 0:
                format_str = f"🔴 **{percent}%**"
            else:
                format_str = "⚪ **0%**"

            clean_job_name = job_name.replace("_", " ").title()
            effects_text += f"• **{clean_job_name}**: {format_str}\n"

        best_job = sorted_effects[0][0].replace("_", " ").title()

        embed = discord.Embed(
            title=f"🌍 Wirtualna Pogoda: {current_weather}",
            description=f"Najwięcej zyskuje dzisiaj: 🏆 **{best_job}** (+{sorted_effects[0][1]}%)!",
            color=discord.Color.gold()
        )
        embed.add_field(name="📊 Mnożniki Prac", value=effects_text, inline=False)
        await ctx.send(embed=embed)

    @commands.command(name="kanalraporty")
    @commands.has_permissions(administrator=True)
    async def kanalraporty(self, ctx, channel: discord.TextChannel):
        await set_raports_channel(  self.bot.db, ctx.guild.id, channel.id)
        await ctx.send(f"✅ Ustawiono kanał raportów: {channel.mention}")


async def setup(bot):
    await bot.add_cog(PogodaCog(bot))