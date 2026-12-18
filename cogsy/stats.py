import discord
from discord.ext import commands
import time
from datapogodabase import (
    get_balance, get_user_job, players_inventory,
    get_user_stocks, get_all_stock_prices,
    get_dev_points, get_development_tree, get_dp_claim_info
)
from config import SHOP, STOCKS


class StatsView(discord.ui.View):
    def __init__(self, bot, author_id: int, target: discord.Member):
        super().__init__(timeout=60)
        self.bot = bot
        self.author_id = author_id
        self.target = target
        self.aktualna_strona = 1
        self.max_strona = 2
        self.message = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author_id:
            await interaction.response.send_message(
                "❌ To nie Twoje menu statystyk! Wpisz `!statystyki`, aby otworzyć własne.",
                ephemeral=True
            )
            return False
        return True

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True
        if self.message:
            try:
                await self.message.edit(view=self)
            except discord.NotFound:
                pass

    async def get_embed(self):
        user_id = self.target.id
        db = self.bot.db
        now = time.time()

        # 1. Pobieramy finanse, pracę i ekwipunek
        balans = await get_balance(db, user_id)
        job_id = await get_user_job(db, user_id) or "bezrobotny"
        p_inv = await players_inventory(db, user_id)

        async with db.execute(
                """SELECT work_count, slots_count, bj_win_count, bj_lose_count, bj_draw_count, 
                          bj_profit, slots_profit, slots_max_win, bj_max_win 
                   FROM minigames_count WHERE user_id = ?""",
                (user_id,)
        ) as cursor:
            row = await cursor.fetchone()

        if row:
            work_cnt, slots_cnt, bj_win, bj_lose, bj_draw, bj_profit, slots_profit, slots_max_win, bj_max_win = row
        else:
            work_cnt, slots_cnt, bj_win, bj_lose, bj_draw, bj_profit, slots_profit, slots_max_win, bj_max_win = 0, 0, 0, 0, 0, 0, 0, 0, 0

        u_stocks = await get_user_stocks(db, user_id)
        db_prices = await get_all_stock_prices(db)
        total_stocks_value = 0
        if u_stocks:
            for item in u_stocks:
                s_id = item[0]
                amt = item[1]
                current_price = db_prices.get(s_id, STOCKS.get(s_id, {}).get("price", 0))
                total_stocks_value += current_price * amt

        user_dp = await get_dev_points(db, user_id)
        dev_levels = await get_development_tree(db, user_id)
        dp_lvl, last_claim = await get_dp_claim_info(db, user_id)

        pending_dp = 0
        if dp_lvl > 0 and last_claim > 0:
            pending_dp = int((now - last_claim) // 3600) * dp_lvl

        # --- STRONA 1: Finanse, Praca, Majątek & Rozwój ---
        if self.aktualna_strona == 1:
            embed = discord.Embed(
                title=f"📊 Profil Gracza: {self.target.display_name}",
                description="Ogólne informacje o majątku, karierze i postępach w IT.",
                color=discord.Color.blue()
            )
            embed.set_thumbnail(url=self.target.display_avatar.url)

            embed.add_field(
                name="💰 Finanse i Praca",
                value=(
                    f"• **Portfel:** `{balans:,}` monet\n"
                    f"• **Obecna praca:** `{job_id.capitalize()}`\n"
                    f"• **Wykonane prace (`!pracuj`):** **{work_cnt}** razy"
                ),
                inline=False
            )

            poziomy_str = f"⚡{dev_levels.get('cd_level', 0)}/5 | 📈{dev_levels.get('exp_level', 0)}/5 | 💵{dev_levels.get('money_level', 0)}/5"
            embed.add_field(
                name="🧬 Drzewko Rozwoju",
                value=(
                    f"• **Punkty Rozwoju:** `{user_dp} DP`\n"
                    f"• **Pasywne DP:** `{dp_lvl} DP/h` (Czeka na wpisanie !odbierz: **{pending_dp} DP**)\n"
                    f"• **Poziomy Pasywek:** {poziomy_str}"
                ),
                inline=False
            )

            embed.add_field(
                name="📈 Giełda i Portfel Akcji",
                value=f"• **Wartość posiadanych akcji:** `{total_stocks_value:,}` monet",
                inline=False
            )

            items_str = ", ".join([i.capitalize() for i in p_inv]) if p_inv else "Brak przedmiotów"
            embed.add_field(
                name="🎒 Ekwipunek (Przedmioty)",
                value=items_str,
                inline=False
            )

            embed.set_footer(text=f"Strona 1 z {self.max_strona} | Użyj przycisków poniżej")
            return embed

        # --- STRONA 2: Kasyno i Bilans Zysków/Strat ---
        elif self.aktualna_strona == 2:
            total_bj = bj_win + bj_lose + bj_draw
            total_casino_profit = bj_profit + slots_profit

            # Obliczanie winrate w Blackjacku
            winrate_bj = int(bj_win / (total_bj - bj_draw) * 100) if total_bj > 0 else 0.0

            if total_casino_profit > 0:
                profit_str = f"🟢 **+{total_casino_profit:,} monet** (Na plusie! 🚀)"
            elif total_casino_profit < 0:
                profit_str = f"🔴 **{total_casino_profit:,} monet** (Na minusie... 💸)"
            else:
                profit_str = f"⚪ **0 monet** (Bilans na czysto)"

            embed = discord.Embed(
                title=f"🎰 Statystyki Kasyna: {self.target.display_name}",
                description="Historia potu, łez, bankructw i gigantycznych wygranych.",
                color=discord.Color.gold()
            )
            embed.set_thumbnail(url=self.target.display_avatar.url)

            embed.add_field(
                name="🎰 Jednoręki Bandyta (Sloty)",
                value=(
                    f"• **Łączna liczba kręceń:** **{slots_cnt}**\n"
                    f"• **Największa wygrana:** `+{slots_max_win:,}` monet\n"
                    f"• **Bilans slotów:** `+{slots_profit:,}` monet" if slots_profit >= 0 else f"• **Bilans slotów:** `{slots_profit:,}` monet"
                ),
                inline=False
            )

            bar_filled = int(winrate_bj // 25)
            progress_bar = "🟩" * bar_filled + "⬛" * (4 - bar_filled)
            embed.add_field(
                name="🃏 Blackjack (BJ) — Bilans i Wyniki",
                value=(
                    f"• **Wygrane:** 🟢 **{bj_win}** | **Przegrane:** 🔴 **{bj_lose}** | **Remisy:** 🟡 **{bj_draw}**\n"
                    f"• **Skuteczność:** **{winrate_bj:.1f}%** {progress_bar}\n"
                    f"• **Razem rozegranych rąk:** **{total_bj}**\n"
                    f"• **Największa wygrana w ręku:** `+{bj_max_win:,}` monet\n"
                    f"• **Całkowity bilans kasyna:** {profit_str}"
                ),
                inline=False
            )

            embed.set_footer(text=f"Strona 2 z {self.max_strona} | Użyj przycisków poniżej")
            return embed

    @discord.ui.button(label="◀ Poprzednia", style=discord.ButtonStyle.blurple)
    async def previous_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.aktualna_strona > 1:
            self.aktualna_strona -= 1
            embed = await self.get_embed()
            await interaction.response.edit_message(embed=embed, view=self)
        else:
            await interaction.response.defer()

    @discord.ui.button(label="Następna ▶", style=discord.ButtonStyle.blurple)
    async def next_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.aktualna_strona < self.max_strona:
            self.aktualna_strona += 1
            embed = await self.get_embed()
            await interaction.response.edit_message(embed=embed, view=self)
        else:
            await interaction.response.defer()


class StatsCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @property
    def db(self):
        return self.bot.db

    @commands.command(name="statystyki", aliases=["stats", "profil"])
    async def statystyki(self, ctx, member: discord.Member = None):
        target = member or ctx.author

        view = StatsView(self.bot, ctx.author.id, target)
        embed = await view.get_embed()

        msg = await ctx.send(embed=embed, view=view)
        view.message = msg


async def setup(bot):
    await bot.add_cog(StatsCog(bot))