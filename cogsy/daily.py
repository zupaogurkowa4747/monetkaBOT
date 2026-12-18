from datapogodabase import add_money, update_user_daily, get_user_daily_data, add_dev_points, get_dp_claim_info, \
    update_dp_claim_time
import time
import discord
from discord.ext import commands
import datetime
class DailyCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="daily", aliases=["codziennie"])
    async def daily(self, ctx):
        user_id = ctx.author.id
        db = self.bot.db
        now = datetime.datetime.now()

        row = await get_user_daily_data(db, user_id)

        base_reward = 20

        if row and row[0] and row[0] != '0':
            try:
                last_date = datetime.datetime.fromisoformat(row[0])
            except ValueError:
                last_date = datetime.datetime.min

            streak = row[1] or 0
            diff = now - last_date

            if diff.total_seconds() < 86400:
                remaining = 86400 - diff.total_seconds()
                hours = int(remaining // 3600)
                minutes = int((remaining % 3600) // 60)
                await ctx.send(
                    f"⏳ {ctx.author.mention}, odebrałeś już dzisiejszą dawkę wiedzy! Kolejna za **{hours}h {minutes}m**.")
                return

            if diff.total_seconds() > 172800:
                streak = 1
            else:
                streak += 1
        else:
            streak = 1

        streak_bonus = min((streak - 1) * 2, 50)
        total_reward = base_reward + streak_bonus

        await add_dev_points(db, user_id, total_reward)
        await update_user_daily(db, user_id, streak, now.isoformat())

        embed = discord.Embed(
            title="💻 Sesja Codingu Zakończona!",
            description=f"Otrzymałeś **{total_reward} Punktów Rozwoju** (`DP`) do wydania w `!skleprozwoju`!",
            color=discord.Color.green()
        )
        embed.add_field(
            name="🔥 Passa (Streak)",
            value=f"**{streak}** dni z rzędu! (Bonus za passę: `+{streak_bonus} DP`)",
            inline=False
        )
        embed.set_footer(text="Wróć jutro, aby utrzymać passę i zbierać punkty na ulepszenia!")
        await ctx.send(embed=embed)

    @commands.command(name="odbierzpkt", aliases=["odbierzpunkty", "odbierz_punkty", "odbierz"])
    async def odbierz_punkty(self, ctx):
        db = self.bot.db
        user_id = ctx.author.id

        lvl, last_claim = await get_dp_claim_info(db, user_id)

        if lvl == 0:
            await ctx.send("❌ Nie posiadasz ulepszenia **Pasywny Generator DP**! Kup je w `!skleprozwoju`.")
            return

        now = time.time()

        if last_claim == 0.0:
            await update_dp_claim_time(db, user_id, now)
            await ctx.send(
                "⚙️ Twój pasywny generator DP został właśnie **uruchomiony**!\n"
                "💡 Od teraz, **za każdym razem, gdy chcesz odebrać zebrane punkty, po prostu wpisz `!odbierz`**."
            )
            return

        hours_passed = int((now - last_claim) // 3600)

        if hours_passed < 1:
            mins_left = int(60 - ((now - last_claim) % 3600) // 60)
            await ctx.send(f"⏳ Generator jeszcze pracuje... Kolejny Punkt Rozwoju za **{mins_left} min**.")
            return

        earned_dp = hours_passed * lvl

        new_time = last_claim + (hours_passed * 3600)

        await add_dev_points(db, user_id, earned_dp)
        await update_dp_claim_time(db, user_id, new_time)

        embed = discord.Embed(
            title="🔋 Pasywny Generator DP",
            description=f"Pomyślnie odebrano **{earned_dp} Punktów Rozwoju** (`DP`)!\nMaszyna pracowała przez **{hours_passed}h**.",
            color=discord.Color.green()
        )
        embed.set_footer(text=f"Obecne tempo: {lvl} DP/h")
        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(DailyCog(bot))