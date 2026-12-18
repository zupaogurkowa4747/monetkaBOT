import os
import discord
from discord.ext import commands


class PomocniczeCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="pomoc", aliases=["help", "komendy"])
    async def pomoc(self, ctx):
        embed = discord.Embed(
            title="📜 Centrum Pomocy — Lista Komend",
            description="Oto pełna lista komend dostępnych w bocie, podzielona na kategorie:",
            color=discord.Color.blue()
        )

        embed.add_field(
            name="💼 Praca i Kwalifikacje",
            value=(
                "• `!prace` — Zobacz listę dostępnych zawodów, zarobki i wymagania.\n"
                "• `!pracuj` — Wykonaj pracę, zarób monety i zdobywaj poziom zawodowy.\n"
                "• `!wybierz <praca>` — Zmień swoją obecną pracę.\n"
                "• `!kursy` — Otwórz menu dostępnych kursów i ścieżek rozwoju.\n"
                "• `!kurs <nazwa>` — Rozpocznij naukę na wybranym kursie."
            ),
            inline=False
        )

        embed.add_field(
            name="🛒 Portfel, Sklep i Ekwipunek",
            value=(
                "• `!portfel [@osoba]` — Sprawdź stan konta w monetach.\n"
                "• `!plecak` *(skróty: `!ekwipunek`, `!inventory`)* — Zobacz swoje przedmioty i akcje.\n"
                "• `!sklep` — Przeglądaj sklep z przedmiotami dającymi bonusy.\n"
                "• `!kup <przedmiot>` — Kup wyznaczony przedmiot ze sklepu.\n"
                "• `!daily` - Odbierz darmowe punkty skilla do wykorzystania w !skleprozwoju."
            ),
            inline=False
        )

        embed.add_field(
            name="📈 Giełda, Inflacja i Pogoda",
            value=(
                "• `!akcje` *(skróty: `!giełda`, `!gielda`)* — Ceny surowców (zmiana równo o :00 i :30).\n"
                "• `!kupakcje <ticker> [ilość]` *(skrót: `!ka`)* — Kup wybrane akcje giełdowe.\n"
                "• `!sprzedajakcje <ticker> [ilość]` *(skrót: `!sa`)* — Sprzedaj akcje z portfela.\n"
                "• `!inflacja` *(skrót: `!inf`)* — Sprawdź mnożnik cen i kapitał serwera.\n"
                "• `!pogodawirtualna` *(skrót: `!pw`)* — Sprawdź wirtualną pogodę i mnożniki prac."
            ),
            inline=False
        )

        embed.add_field(
            name="🎰 Kasyno & Minigry",
            value=(
                "• `!blackjack <stawka/all>` *(skrót: `!bj`)* — Zagraj w Blackjacka z krupierem.\n"
                "• `!sloty <stawka/all>` - zagraj w Sloty!"

            ),
            inline=False
        )

        embed.add_field(
            name="⚙️ Administracja & Deweloper",
            value=(
                "• `!kanalraporty #kanał` — Ustaw kanał na raporty rynkowe i pogodowe.\n"
            ),
            inline=False
        )

        embed.set_footer(text="Wpisz wybraną komendę na kanale tekstowym! • Wymagany prefix: !")
        await ctx.send(embed=embed)

    @commands.command(name="reloadall", aliases=["reload"])
    @commands.is_owner()
    async def reload_all_cogs(self, ctx):
        success_count = 0
        failed_list = []

        for filename in os.listdir("./cogsy"):
            if filename.endswith(".py"):
                extension_name = f"cogsy.{filename[:-3]}"
                try:
                    if extension_name in self.bot.extensions:
                        await self.bot.reload_extension(extension_name)
                    else:
                        await self.bot.load_extension(extension_name)
                    success_count += 1
                except Exception as e:
                    failed_list.append(f"`{filename}`: {e}")

        embed = discord.Embed(
            title="🔄 Przeładowanie Cogów",
            color=discord.Color.green()
        )
        embed.description = f"✅ Pomyślnie załadowano/odświeżono: **{success_count}** moduł(ów)."

        if failed_list:
            embed.add_field(
                name="❌ Błędy podczas ładowania",
                value="\n".join(failed_list),
                inline=False
            )

        await ctx.send(embed=embed)

    @reload_all_cogs.error
    async def reload_all_cogs_error(self, ctx, error):
        if isinstance(error, commands.NotOwner):
            await ctx.send("❌ Ta komenda jest zarezerwowana wyłącznie dla właściciela bota!")
        else:
            raise error


async def setup(bot):
    await bot.add_cog(PomocniczeCog(bot))