import discord
import random
from discord.ext import commands, tasks
from datetime import datetime, time
from zoneinfo import ZoneInfo
POLISH_TIMEZONE = ZoneInfo("Europe/Warsaw")
from datapogodabase import (
    get_balance, add_money, get_economy_state, get_total_wealth,
    update_economy_state, add_user_stock, get_stock_amount,
    save_stock_prices, load_and_sync_stocks, get_all_weather_channels
)

stock_times = [
    time(hour=h, minute=m, tzinfo=POLISH_TIMEZONE)
    for h in range(24)
    for m in (0, 30)
]

from config import STOCKS

class StronyGieldyView(discord.ui.View):
    def __init__(self, author_id: int):
        super().__init__(timeout=60)
        self.author_id = author_id
        self.aktualna_strona = 1
        self.max_strona = 3
        self.message = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author_id:
            await interaction.response.send_message("❌ To nie Twoje menu! Wpisz `!gielda`, aby otworzyć własne.",
                                                    ephemeral=True)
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

    def get_embed(self) -> discord.Embed:
        titles = {
            1: "📦 Surowce & Bezpieczne Przystanie (Strona 1/3)",
            2: "💻 Technologia & Branża IT (Strona 2/3)",
            3: "🚀 Krypto & Spekulacja (Strona 3/3)"
        }

        embed = discord.Embed(
            title=f"📈 Giełda Papierów Wartościowych — {titles.get(self.aktualna_strona, '')}",
            description="Użyj `!kupakcje <ticker> <ilość>`, aby kupić akcje.\n*Ceny na giełdzie aktualizują się automatycznie co 30 minut z mechaniką rynkową!*",
            color=discord.Color.gold()
        )

        page_stocks = {ticker: data for ticker, data in STOCKS.items() if data.get("page") == self.aktualna_strona}

        for ticker, data in page_stocks.items():
            price = data["price"]
            old_price = data.get("old_price", price)

            if old_price > 0:
                diff_pct = round(((price - old_price) / old_price) * 100, 2)
            else:
                diff_pct = 0.0

            if diff_pct > 0:
                trend = f"🟢 **+{diff_pct}%**"
            elif diff_pct < 0:
                trend = f"🔴 **{diff_pct}%**"
            else:
                trend = "⚪ **0.0%**"

            value_text = (
                f"💵 Cena: **{price:,} monet** ({trend})\n"
                f"⚡ Zmienność: `{int(data['volatility'] * 100)}%`\n"
                f"📝 *{data['desc']}*\n"
            )
            embed.add_field(
                name=f"📊 {data['name']} (`{ticker}`)",
                value=value_text,
                inline=False
            )

        embed.set_footer(text=f"Strona {self.aktualna_strona} z {self.max_strona} | Wpisz !kupakcje / !sprzedajakcje")
        return embed

    @discord.ui.button(label="◀ Poprzednia", style=discord.ButtonStyle.blurple)
    async def previous_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.aktualna_strona > 1:
            self.aktualna_strona -= 1
            await interaction.response.edit_message(embed=self.get_embed(), view=self)
        else:
            await interaction.response.defer()

    @discord.ui.button(label="Następna ▶", style=discord.ButtonStyle.blurple)
    async def next_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.aktualna_strona < self.max_strona:
            self.aktualna_strona += 1
            await interaction.response.edit_message(embed=self.get_embed(), view=self)
        else:
            await interaction.response.defer()


class GieldaCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.stocks_cycle_loop.start()
        self.daily_inflation_loop.start()

    def cog_unload(self):
        self.stocks_cycle_loop.cancel()
        self.daily_inflation_loop.cancel()

    @tasks.loop(time=stock_times)
    async def stocks_cycle_loop(self):
        for ticker, data in STOCKS.items():
            data["old_price"] = data["price"]

            streak = data.get("streak", 0)

            szansa_na_wzrost = 0.60

            if streak < 0:
                szansa_na_wzrost += abs(streak) * 0.12
            elif streak > 0:
                szansa_na_wzrost -= streak * 0.10


            szansa_na_wzrost = max(0.10, min(0.90, szansa_na_wzrost))

            current_price = data["price"]

            if random.random() < szansa_na_wzrost:
                fluctuation = random.uniform(0.01, data["volatility"])
                new_price = current_price * (1 + fluctuation)
                calculated_price = round(new_price)
                if calculated_price <= current_price:
                    data["price"] = current_price + 1
                else:
                    data["price"] = max(1, int(new_price))

                data["streak"] = max(1, streak + 1) if streak > 0 else 1
            else:
                fluctuation = random.uniform(0.01, data["volatility"])
                data["price"] = max(1, int(data["price"] * (1 - fluctuation)))
                data["streak"] = min(-1, streak - 1) if streak < 0 else -1

        await save_stock_prices(self.bot.db, STOCKS)

    @stocks_cycle_loop.before_loop
    async def before_stocks_cycle(self):
        await self.bot.wait_until_ready()
        await load_and_sync_stocks(self.bot.db, STOCKS)
        for ticker, data in STOCKS.items():
            data["old_price"] = data["price"]

    @tasks.loop(minutes=1)
    async def daily_inflation_loop(self):
        now_pl = datetime.now(POLISH_TIMEZONE)

        if now_pl.hour == 12 and now_pl.minute == 0:
            total_wealth = await get_total_wealth(self.bot.db) or 0
            if total_wealth < 10000:
                print(f"📉 [INFLACJA] Majątek serwera ({total_wealth}) jest za mały (< 10000), pomijam.")
                return

            multiplier, active, last_rate = await get_economy_state(self.bot.db)
            possible_rates = [-0.02, -0.01, 0.005, 0.015, 0.03]
            chosen_rate = random.choices(possible_rates, weights=[5, 20, 45, 20, 10])[0]

            new_multiplier = round(multiplier * (1 + chosen_rate), 4)
            new_multiplier = max(0.5, min(3.0, new_multiplier))
            await update_economy_state(self.bot.db, new_multiplier, 1, chosen_rate)
            print(f"📈 [INFLACJA] Zaktualizowano wskaźnik ekonomiczny! Nowy mnożnik: {new_multiplier}")

            # --- WYSYŁANIE WIADOMOŚCI NA KANAŁY RAPORTÓW ---
            procent = round(chosen_rate * 100, 2)
            znak = "+" if procent > 0 else ""

            embed = discord.Embed(
                title="🏛️ Raport Ekonomiczny: Zmiana Inflacji",
                description=(
                    f"Rada Gospodarcza opublikowała najnowsze dane dotyczące waluty!\n\n"
                    f"📊 **Zmiana wskaźnika:** `{znak}{procent}%`\n"
                    f"💵 **Nowy ogólny mnożnik cen:** `{new_multiplier}x`"
                ),
                color=discord.Color.gold()
            )

            # Pobieramy zapisane kanały z bazy danych (tak samo jak pogoda)
            list_of_channels = await get_all_weather_channels(self.bot.db)
            print(f"🏛️ [INFLACJA] Znalezione kanały raportów w bazie: {list_of_channels}")

            for channel_id in list_of_channels:
                if not channel_id:
                    continue
                try:
                    channel = self.bot.get_channel(channel_id) or await self.bot.fetch_channel(channel_id)
                    if channel:
                        await channel.send(embed=embed)
                        print(f"✅ [INFLACJA] Wysłano raport ekonomiczny na kanał {channel.id}")
                    else:
                        print(f"⚠️ [INFLACJA] Nie znaleziono kanału o ID: {channel_id}")
                except Exception as e:
                    print(f"❌ [INFLACJA] Błąd wysyłania na kanał {channel_id}: {e}")

    @daily_inflation_loop.before_loop
    async def before_daily_inflation(self):
        await self.bot.wait_until_ready()
    @daily_inflation_loop.before_loop
    async def before_daily_inflation(self):
        await self.bot.wait_until_ready()

    @daily_inflation_loop.before_loop
    async def before_daily_inflation(self):
        await self.bot.wait_until_ready()

    @commands.command(name="resetgielda")
    @commands.is_owner()
    async def resetgielda(self, ctx):
        base_prices = {
            "DREWNO": 20, "MIEDZ": 60, "SREBRO": 300, "ZLOTO": 2500,
            "GAMEDEV": 400, "AI": 1200, "CYBERSEC": 3500, "CHMURA": 8000,
            "DOGE": 50, "ETH": 4500, "BTC": 18000, "ROBOTIX": 50000
        }

        for ticker, price in base_prices.items():
            if ticker in STOCKS:
                STOCKS[ticker]["price"] = price
                STOCKS[ticker]["old_price"] = price
                STOCKS[ticker]["streak"] = 0  # Resetujemy też serię

        await save_stock_prices(self.bot.db, STOCKS)
        await ctx.send("✅ **Ceny na giełdzie i statystyki rynkowe zostały pomyślnie zresetowane!**")

    @commands.command(name="akcje", aliases=["giełda", "gielda", "surowce"])
    async def akcje(self, ctx):
        view = StronyGieldyView(ctx.author.id)
        msg = await ctx.send(embed=view.get_embed(), view=view)
        view.message = msg

    @commands.command(name="kupakcje", aliases=["ka", "kup_akcje"])
    async def kupakcje(self, ctx, ticker: str = None, ilosc: int = 1):
        if not ticker:
            await ctx.send("❌ Podaj nazwę akcji! Przykładowe użycie: `!kupakcje ZLOTO 2`")
            return
        ticker = ticker.upper()

        if ticker not in STOCKS:
            await ctx.send("❌ Nie ma takiej akcji na giełdzie. Wpisz `!akcje`, aby zobaczyć listę.")
            return

        if ilosc <= 0:
            await ctx.send("❌ Ilość musi być większa niż 0!")
            return

        price_unitary = STOCKS[ticker]["price"]
        all_cost = price_unitary * ilosc

        balance = await get_balance(self.bot.db, ctx.author.id)
        if balance < all_cost:
            await ctx.send(f"💸 Nie masz tyle kasy! Potrzebujesz **{all_cost:,} monet**, a masz **{balance:,}**.")
            return

        await add_money(self.bot.db, ctx.author.id, -all_cost)
        await add_user_stock(self.bot.db, ctx.author.id, ticker, ilosc, price_unitary)

        embed = discord.Embed(
            title="📈 Zakup Akcji",
            description=(
                f"Kupiłeś **{ilosc}x {STOCKS[ticker]['name']}** za **{all_cost:,} monet**!\n"
                f"Cena za sztukę: `{price_unitary:,}` monet."
            ),
            color=discord.Color.green()
        )
        await ctx.send(embed=embed)

    @commands.command(name="sprzedajakcje", aliases=["sa", "sprzedaj_akcje"])
    async def sprzedaj_akcje(self, ctx, ticker: str = None, ilosc: int = 1):
        if not ticker:
            await ctx.send("❌ Podaj nazwę akcji! Przykładowe użycie: `!sprzedajakcje ZLOTO 2`")
            return


        ticker = ticker.upper()

        if ticker not in STOCKS:
            await ctx.send("❌ Nie ma takiej akcji na giełdzie.")
            return

        if ilosc <= 0:
            await ctx.send("❌ Ilość musi być większa niż 0!")
            return

        held = await get_stock_amount(self.bot.db, ctx.author.id, ticker) or 0
        if held < ilosc:
            await ctx.send(f"❌ Nie masz tylu akcji! Posiadasz obecnie: **{held}x {ticker}**.")
            return
        
        unit_price = STOCKS[ticker]["price"]
        profit = unit_price * ilosc

        await add_user_stock(self.bot.db, ctx.author.id, ticker, -ilosc)
        await add_money(self.bot.db, ctx.author.id, profit)

        embed = discord.Embed(
            title="📉 Sprzedaż Akcji",
            description=(
                f"Sprzedałeś **{ilosc}x {STOCKS[ticker]['name']}** za **{profit:,} monet**!\n"
                f"Otrzymałeś gotówkę do portfela."
            ),
            color=discord.Color.gold()
        )
        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(GieldaCog(bot))