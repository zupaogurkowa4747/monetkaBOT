import discord
import time
from discord.ext import commands
from datapogodabase import (
    add_money, get_balance, has_qualification,
    start_course, get_active_course, add_qualification
)

from config import COURSES_DATA

class StronyKursowView(discord.ui.View):
    def __init__(self, author_id: int, user_quals: set, active_course: tuple):
        super().__init__(timeout=60)
        self.author_id = author_id
        self.aktualna_strona = 0
        self.users_quals = user_quals
        self.active_course = active_course  # (course_id, finish_timestamp) lub None
        self.message = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author_id:
            await interaction.response.send_message("❌ To nie Twoje menu! Wpisz `!kursy`, aby otworzyć własne.", ephemeral=True)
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

    def get_embed(self):
        def stan(id_course, need_id=None):
            if id_course in self.users_quals:
                return "✅ Ukończono"

            # Sprawdź czy użytkownik obecnie "siedzi na książkach" z tego kursu
            if self.active_course and self.active_course[0] == id_course:
                pozostalo = self.active_course[1] - time.time()
                if pozostalo > 0:
                    minuty = int(pozostalo // 60)
                    godziny = minuty // 60
                    minuty_res = minuty % 60
                    czas_txt = f"{godziny}h {minuty_res}m" if godziny > 0 else f"{minuty_res}m"
                    return f"⏳ Nauka w toku (Blokada pracy jeszcze przez: **{czas_txt}**)"

            req_txt = f" (Wymaga: `{need_id}`)" if need_id else ""
            return f"❌ Brak{req_txt}"

        def c(key):
            kurs = COURSES_DATA[key]
            h = kurs["czas"] / 60
            h_txt = f"{int(h)}h" if h.is_integer() else f"{h:g}h"
            return f"Cena: {kurs['cena']:,} monet | Czas nauki: {h_txt}"

        strony = [
            {
                "tytul": "📚 Kursy Podstawowe (Strona 1/4)",
                "opis": (
                    f"🏫 **Szkoła Średnia** (`szkola`)\n"
                    f"{c('szkola')}\n"
                    f"Stan: {stan('szkola')}\n"
                    f"*Odblokowuje prace średniego szczebla.*\n\n"
                    f"💻 **Bootcamp Programowania** (`programowanie`)\n"
                    f"{c('programowanie')}\n"
                    f"Stan: {stan('programowanie', 'szkola')}\n"
                    f"*Odblokowuje pracę jako Programista.*"
                ),
            },
            {
                "tytul": "🛡️ Ścieżka: Cyberbezpieczeństwo (Strona 2/4)",
                "opis": (
                    f"🌐 **Certyfikat Administratora Sieci** (`sieci`)\n"
                    f"{c('sieci')}\n"
                    f"Stan: {stan('sieci', 'programowanie')}\n"
                    f"*Odblokowuje Serwisanta Sieci.*\n\n"
                    f"🕵️ **Studia: Ethical Hacking & Cybersec** (`cybersec`)\n"
                    f"{c('cybersec')}\n"
                    f"Stan: {stan('cybersec', 'sieci')}\n"
                    f"*Odblokowuje Ethical Hackera.*"
                ),
            },
            {
                "tytul": "🤖 Ścieżka: Sztuczna Inteligencja (Strona 3/4)",
                "opis": (
                    f"📊 **Certyfikat Data Analyst** (`analiza_danych`)\n"
                    f"{c('analiza_danych')}\n"
                    f"Stan: {stan('analiza_danych', 'programowanie')}\n"
                    f"*Odblokowuje Analityka Danych.*\n\n"
                    f"🧠 **Studia Inżynierskie: AI & Machine Learning** (`ai`)\n"
                    f"{c('ai')}\n"
                    f"Stan: {stan('ai', 'analiza_danych')}\n"
                    f"*Odblokowuje Inżyniera AI.*"
                ),
            },
            {
                "tytul": "🎮 Ścieżka: GameDev (Strona 4/4)",
                "opis": (
                    f"🕹️ **Szkolenie: Silniki Unity & Unreal** (`silniki_gier`)\n"
                    f"{c('silniki_gier')}\n"
                    f"Stan: {stan('silniki_gier', 'programowanie')}\n"
                    f"*Odblokowuje Indie Deva.*\n\n"
                    f"🚀 **Akademia GameDev & Projektowania Gier** (`gamedev`)\n"
                    f"{c('gamedev')}\n"
                    f"Stan: {stan('gamedev', 'silniki_gier')}\n"
                    f"*Odblokowuje Gamedev Leada.*"
                ),
            },
        ]

        dane = strony[self.aktualna_strona]
        embed = discord.Embed(
            title=dane["tytul"],
            description=dane["opis"],
            color=discord.Color.blue(),
        )
        embed.set_footer(text="Wpisz !kurs <nazwa> aby zakupić i rozpocząć naukę")
        return embed

    @discord.ui.button(label="◀ Poprzednia", style=discord.ButtonStyle.blurple)
    async def previous_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.aktualna_strona > 0:
            self.aktualna_strona -= 1
            await interaction.response.edit_message(embed=self.get_embed(), view=self)
        else:
            await interaction.response.defer()

    @discord.ui.button(label="Następna ▶", style=discord.ButtonStyle.blurple)
    async def next_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.aktualna_strona < 3:
            self.aktualna_strona += 1
            await interaction.response.edit_message(embed=self.get_embed(), view=self)
        else:
            await interaction.response.defer()


class KursyCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @property
    def db(self):
        return self.bot.db

    @commands.command(name="kursy")
    async def list_kursy(self, ctx):
        user_id = ctx.author.id
        user_quals = set()
        for course_id in COURSES_DATA.keys():
            if await has_qualification(self.db, user_id, course_id):
                user_quals.add(course_id)

        active_course = await get_active_course(self.db, user_id)

        view = StronyKursowView(user_id, user_quals, active_course)
        msg = await ctx.send(embed=view.get_embed(), view=view)
        view.message = msg

    @commands.command(name="kurs")
    async def buy_course(self, ctx, nazwa_kursu: str = None):
        if not nazwa_kursu:
            await ctx.send("❌ Podaj nazwę kursu! Przykład: `!kurs programowanie`.")
            return

        nazwa_kursu = nazwa_kursu.lower()
        if nazwa_kursu not in COURSES_DATA:
            await ctx.send("❌ Taki kurs nie istnieje! Wpisz `!kursy`.")
            return

        kurs_info = COURSES_DATA[nazwa_kursu]
        user_id = ctx.author.id

        if await has_qualification(self.db, user_id, nazwa_kursu):
            await ctx.send("✅ Ukończyłeś już ten kurs!")
            return

        active_course = await get_active_course(self.db, user_id)
        if active_course:
            pozostalo = active_course[1] - time.time()
            if pozostalo > 0:
                minuty = int(pozostalo // 60) + 1
                await ctx.send(f"❌ Masz już aktywny kurs! Nie możesz studiować dwóch rzeczy naraz. Blokada pracy potrwa jeszcze ok. **{minuty} min**.")
                return

        wymaganie = kurs_info["wymaga"]
        if wymaganie and not await has_qualification(self.db, user_id, wymaganie):
            wymagany_kurs_nazwa = COURSES_DATA[wymaganie]["nazwa"]
            await ctx.send(f"❌ Najpierw musisz ukończyć kurs: **{wymagany_kurs_nazwa}** (`{wymaganie}`)!")
            return

        stan_konta = await get_balance(self.db, user_id)
        cena = kurs_info["cena"]

        if stan_konta < cena:
            await ctx.send(f"❌ Nie masz wystarczająco monet! Kurs kosztuje **{cena} monet**, a Ty masz **{stan_konta}**.")
            return

        czas_trwania_sekundy = kurs_info["czas"] * 60
        finish_timestamp = time.time() + czas_trwania_sekundy

        await add_money(self.db, user_id, -cena)
        await add_qualification(self.db, user_id, nazwa_kursu)
        await start_course(self.db, user_id, nazwa_kursu, finish_timestamp)

        godziny_info = kurs_info["czas"] / 60
        await ctx.send(
            f"🎉 Zakupiono i rozpoczęto naukę kursu **{kurs_info['nazwa']}** za **{cena:,} monet**!\n"
            f"✅ Kwalifikacja została **przydzielona od razu**!\n"
            f"⏳ Jednak ze względu na intensywną naukę, przez najbliższe **{godziny_info:g}h** nie możesz pracować (`!pracuj`).")

async def setup(bot):
    await bot.add_cog(KursyCog(bot))