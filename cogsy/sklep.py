import discord
from discord.ext import commands
from datapogodabase import (
    get_balance, players_inventory, has_item, add_money,
    get_economy_state, get_user_stocks, get_all_stock_prices
)

from config import STOCKS, SHOP

class SklepCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command()
    async def portfel(self, ctx, member: discord.Member = None):
        target = member or ctx.author
        balans = await get_balance(self.bot.db, target.id)
        await ctx.send(f"💰 Stan portfela `{target.display_name}`: **{balans:,} monet**")

    @commands.command(name="plecak", aliases=["ekwipunek"])
    async def plecak(self, ctx):
        p_inv = await players_inventory(self.bot.db, ctx.author.id)
        u_stocks = await get_user_stocks(self.bot.db, ctx.author.id)

        if not p_inv and not u_stocks:
            await ctx.send("🎒 Twój ekwipunek jest pusty!")
            return

        embed = discord.Embed(title=f"🎒 Ekwipunek `{ctx.author.display_name}`", color=discord.Color.green())

        # 1. PRZEDMIOTY
        if p_inv:
            txt = "".join([f"• **{i.capitalize()}**: {SHOP.get(i, {}).get('opis', '')}\n" for i in p_inv])
            embed.add_field(name="📦 Przedmioty", value=txt, inline=False)

        # 2. AKCJE Z PROFITAMI / STRATAMI
        if u_stocks:
            db_prices = await get_all_stock_prices(self.bot.db)
            total_current_value = 0
            total_invested = 0
            stocks_txt = ""

            for item in u_stocks:
                s_id = item[0]
                amt = item[1]
                avg_buy_price = item[2] if len(item) > 2 else 0.0

                current_price = db_prices.get(s_id, STOCKS.get(s_id, {}).get("price", 0))

                stock_current_val = current_price * amt
                stock_invested_val = avg_buy_price * amt if avg_buy_price > 0 else stock_current_val

                total_current_value += stock_current_val
                total_invested += stock_invested_val

                profit_loss = stock_current_val - stock_invested_val
                if avg_buy_price > 0:
                    profit_pct = round(((current_price - avg_buy_price) / avg_buy_price) * 100, 1)
                else:
                    profit_pct = 0.0

                if profit_loss > 0:
                    trend_str = f"🟢 **+{profit_loss:,.0f} m** (`+{profit_pct}%`)"
                elif profit_loss < 0:
                    trend_str = f"🔴 **{profit_loss:,.0f} m** (`{profit_pct}%`)"
                else:
                    trend_str = "⚪ **0 m** (`0%`)"

                stock_name = STOCKS.get(s_id, {}).get("name", s_id)
                stocks_txt += f"• **{stock_name}** (`{s_id}`): {amt} szt. — **{stock_current_val:,} m** | Bilans: {trend_str}\n"

            total_profit = total_current_value - total_invested
            if total_invested > 0:
                total_pct = round((total_profit / total_invested) * 100, 1)
            else:
                total_pct = 0.0

            if total_profit > 0:
                summary_trend = f"🟢 **+{total_profit:,.0f} monet** (+{total_pct}%)"
            elif total_profit < 0:
                summary_trend = f"🔴 **{total_profit:,.0f} monet** ({total_pct}%)"
            else:
                summary_trend = "⚪ **0 monet** (0%)"

            stocks_txt += (
                f"\n📊 **Aktualna wartość portfela:** **{total_current_value:,} monet**\n"
                f"📈 **Łączny bilans zysków/strat:** {summary_trend}"
            )
            embed.add_field(name="📈 Posiadane Akcje & Bilans", value=stocks_txt, inline=False)

        await ctx.send(embed=embed)

    @commands.command()
    async def sklep(self, ctx):
        mult, _, _ = await get_economy_state(self.bot.db)
        embed = discord.Embed(title="🛒 Sklep", color=discord.Color.dark_red())
        for name, data in SHOP.items():
            price = int(data['cena'] * mult)
            embed.add_field(name=f"{name.capitalize()} - {price:,} monet", value=data['opis'], inline=False)
        await ctx.send(embed=embed)

    @commands.command()
    async def kup(self, ctx, item: str = None):
        if not item or item.lower() not in SHOP:
            await ctx.send("❌ Podaj poprawną nazwę przedmiotu z `!sklep`!")
            return
        item = item.lower()
        if await has_item(self.bot.db, ctx.author.id, item):
            await ctx.send("⚠️ Masz już ten przedmiot!")
            return

        mult, _, _ = await get_economy_state(self.bot.db)
        price = int(SHOP[item]["cena"] * mult)
        balance = await get_balance(self.bot.db, ctx.author.id)

        if price > balance:
            await ctx.send(f"💸 Za mało monet (koszt: {price:,} monet).")
            return

        await add_money(self.bot.db, ctx.author.id, -price)
        await self.bot.db.execute("INSERT INTO items (user_id, item_id) VALUES (?, ?)", (ctx.author.id, item))
        await self.bot.db.commit()
        await ctx.send(f"🎉 Zakupiono **{item.capitalize()}** za **{price:,} monet**!")


async def setup(bot):
    await bot.add_cog(SklepCog(bot))