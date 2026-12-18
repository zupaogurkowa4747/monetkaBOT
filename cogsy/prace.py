import discord
import asyncio
import random
import os
import math
import time
from discord.ext import commands, tasks
from google import genai
from datapogodabase import (
    get_balance, get_user_job, has_item, add_money, set_job,
    add_job_level, check_level_up, get_job_level, get_required_exp,
    get_current_weather, get_random_ai_response, save_ai_responses,
    has_qualification, get_last_job_change, get_state_timestamp, set_state_timestamp, get_active_course,
    get_total_sum_job_levels, add_user_stat, get_development_tree
)
from zmianapracy import ConfirmJobChangeView
from config import JOBS, WEATHER_EFFECTS

def get_weather_multiplier(weather_name: str, job_id: str) -> float:
    if not weather_name:
        return 1.0
    effects = WEATHER_EFFECTS.get(weather_name, {})
    return effects.get(job_id, 1.0)

ai_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


async def generate_ai_text(prompt: str) -> str:
    ilosc_znakow = len(prompt)
    szacowane_tokeny = ilosc_znakow // 4
    print(f"📡 WYSYŁAM PROMPT | Znaków: {ilosc_znakow} | Szacowane tokeny: ~{szacowane_tokeny}")
    # -------------------------------------------

    for attempt in range(3):
        try:
            response = await ai_client.aio.models.generate_content(
                model='gemini-flash-lite-latest',
                contents=prompt,
            )

            if response.usage_metadata:
                zuzyte_tokeny = response.usage_metadata.total_token_count
                print(f"✅ SUKCES | Faktycznie zużyto tokenów (prompt + odpowiedź): {zuzyte_tokeny}")

            return response.text
        except Exception as e:
            print(f"⚠️ Próba {attempt + 1}/3 nie powiodła się: {e}")
            await asyncio.sleep(2)

    return None

class StronyPracView(discord.ui.View):
    def __init__(self, author_id: int, current_job: str, user_qualifications: set):
        super().__init__(timeout=60)
        self.author_id = author_id  # ID autora komendy
        self.aktualna_strona = 0
        self.current_job = current_job
        self.user_quals = user_qualifications
        self.message = None  # Wyłączenie przycisków po czasie

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author_id:
            await interaction.response.send_message(
                "❌ To nie Twoje menu! Wpisz `!prace`, aby otworzyć własne.",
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

    def get_embed(self) -> discord.Embed:
        def stan_pracy(job_id, req_course=None):
            if self.current_job == job_id:
                return "✅ **Obecna praca**"
            if req_course and req_course not in self.user_quals:
                return f"🔒 Brak kursu (`{req_course}`)"
            return "💼 Dostępna"

        strony = [
            {
                "tytul": "🔰 Początek & Usługi (Strona 1/5)",
                "opis": (
                    f"🪙 **Żebrak** (`żebrak`)\n"
                    f"Zarobki: 0–130 monet | Kurs: Brak\n"
                    f"Stan: {stan_pracy('żebrak')}\n"
                    f"*Zbieranie drobnych na ulicy – czysty hazard!*\n\n"
                    f"🧽 **Zmywak** (`zmywak`)\n"
                    f"Zarobki: 60–90 monet | Kurs: Brak\n"
                    f"Stan: {stan_pracy('zmywak')}\n"
                    f"*Pucowanie garów na zapleczu. Wypłata pewna jak w banku.*\n\n"
                    f"🍹 **Barman** (`barman`)\n"
                    f"Zarobki: 180–280 monet | Kurs: `szkola`\n"
                    f"Stan: {stan_pracy('barman', 'szkola')}\n"
                    f"*Mieszanie drinków i zgarnianie soczystych napiwków.*\n\n"
                    f"🛡️ **Ochroniarz** (`ochroniarz`)\n"
                    f"Zarobki: 180–280 monet | Kurs: `szkola`\n"
                    f"Stan: {stan_pracy('ochroniarz', 'szkola')}\n"
                    f"*Pilnowanie porządku w klubie i użeranie się z klientami.*"
                ),
            },
            {
                "tytul": "💻 Główny Pomost IT (Strona 2/5)",
                "opis": (
                    f"💻 **Programista** (`programista`)\n"
                    f"Zarobki: 320–580 monet | Kurs: `programowanie`\n"
                    f"Stan: {stan_pracy('programista', 'programowanie')}\n"
                    f"*Litry kawy, naprawianie bugów o 3 rano i oficjalny przepustka do wszystkich specjalizacji IT (AI, GameDev, CyberSec).*"
                ),
            },
            {
                "tytul": "🤖 Ścieżka: AI & Data Science (Strona 3/5)",
                "opis": (
                    f"📊 **Analityk Danych** (`analityk_danych`)\n"
                    f"Zarobki: 900–1500 monet | Wymagany Lvl: 10 | Kurs: `analiza_danych`\n"
                    f"Stan: {stan_pracy('analityk_danych', 'analiza_danych')}\n"
                    f"*Prześwietlanie baz SQL i analizowanie wykresów.*\n\n"
                    f"🤖 **Inżynier AI** (`inzynier_ai`)\n"
                    f"Zarobki: 3400-3600 monet | Wymagany Lvl: 12 | Kurs: `ai`\n"
                    f"Stan: {stan_pracy('inzynier_ai', 'ai')}\n"
                    f"*Trenowanie modeli ML i tworzenie sztucznej inteligencji.*"
                ),
            },
            {
                "tytul": "🎮 Ścieżka: GameDev (Strona 4/5)",
                "opis": (
                    f"🕹️ **Indie Dev** (`indie_dev`)\n"
                    f"Zarobki: 800–1000 monet | Wymagany Lvl: 10 | Kurs: `silniki_gier`\n"
                    f"Stan: {stan_pracy('indie_dev', 'silniki_gier')}\n"
                    f"*Siedzenie w piwnicy i dłubanie własnej gry.*\n\n"
                    f"🏆 **Gamedev Lead** (`gamedev_lead`)\n"
                    f"Zarobki: 4000–5000 monet | Wymagany Lvl: 12 | Kurs: `gamedev`\n"
                    f"Stan: {stan_pracy('gamedev_lead', 'gamedev')}\n"
                    f"*Kierowanie własnym studiem gier i wydawanie gier AAA.*"
                ),
            },
            {
                "tytul": "🛡️ Ścieżka: Cyberbezpieczeństwo & Sieci (Strona 5/5)",
                "opis": (
                    f"🔌 **Serwisant Sieci** (`serwisant_sieci`)\n"
                    f"Zarobki: 900–1500 monet | Wymagany Lvl: 10 | Kurs: `sieci`\n"
                    f"Stan: {stan_pracy('serwisant_sieci', 'sieci')}\n"
                    f"*Zarabianie rur Ethernet i ratowanie serwerowni.*\n\n"
                    f"🕵️ **Ethical Hacker** (`ethical_hacker`)\n"
                    f"Zarobki: 3000–4000 monet | Wymagany Lvl: 12 | Kurs: `cybersec`\n"
                    f"Stan: {stan_pracy('ethical_hacker', 'cybersec')}\n"
                    f"*Kontrolowane włamania na zlecenie firm i zgarnianie grubej kasy.*"
                ),
            },
        ]

        dane = strony[self.aktualna_strona]
        embed = discord.Embed(
            title=f"💼 {dane['tytul']}",
            description=dane["opis"],
            color=discord.Color.blue(),
        )
        embed.set_footer(
            text="Wpisz !wybierz <nazwa>, aby zmienić pracę | Przewijaj strzałkami"
        )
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
        if self.aktualna_strona < 4:
            self.aktualna_strona += 1
            await interaction.response.edit_message(embed=self.get_embed(), view=self)
        else:
            await interaction.response.defer()


class PraceCog(commands.Cog):
    COOLDOWN_SECONDS: int = 12 * 3600
    DEV_MODE = False

    def __init__(self, bot):
        self.bot = bot
        self.last_work_time = {}
        self.training_until = {}
        self.ai_cache_loop.start()

    def cog_unload(self):
        self.ai_cache_loop.cancel()

    @tasks.loop(hours=24)
    async def ai_cache_loop(self):
        if self.DEV_MODE:
            print("dev mode wlaczony")
            return

        now = time.time()
        last_run = await get_state_timestamp(self.bot.db, "last_ai_cache_time") or 0.0

        if now - last_run < 20 * 3600 and last_run != 0:
            print("📦 Pula tekstów AI jest świeża.")
            return

        print("🔄 Rozpoczynam dobowe generowanie dużej puli tekstów AI dla prac...")

        tiers_data = [
            ("low",
             "Napisz 12 RÓŻNYCH, bardzo krótkich (max 12 słów) i złośliwych zdań od szefa do nowicjusza w pracy '{job_name}'. Wyśmiej jego nieporadność. Rozdziel opcje znakiem '|||'. Format: zdanie1|||zdanie2|||...|||zdanie12. Zero innych tekstów, powitań czy numeracji."),
            ("mid",
             "Napisz 12 RÓŻNYCH, bardzo krótkich (max 12 słów) i ironicznych zdań od szefa do średniaka w pracy '{job_name}'. Wytknij mu popełniane błędy. Rozdziel opcje znakiem '|||'. Format: zdanie1|||zdanie2|||...|||zdanie12. Zero innych tekstów, powitań czy numeracji."),
            ("high",
             "Napisz 12 RÓŻNYCH, bardzo krótkich (max 12 słów) zdań pełnych szacunku od szefa do weterana w pracy '{job_name}'. Doceń jego mistrzostwo. Rozdziel opcje znakiem '|||'. Format: zdanie1|||zdanie2|||...|||zdanie12. Zero innych tekstów, powitań czy numeracji.")
        ]

        sem = asyncio.Semaphore(3)

        async def fetch_and_save(job_id, tier, prompt_template):
            async with sem:
                prompt = prompt_template.format(job_name=job_id)
                try:
                    res = await generate_ai_text(prompt)
                    if res:
                        texts = [t.strip() for t in res.split("|||") if t.strip()]
                        valid_texts = [t for t in texts if len(t) < 150]
                        if valid_texts:
                            await save_ai_responses(self.bot.db, job_id, tier, valid_texts)
                except Exception as e:
                    print(f"❌ Błąd AI dla {job_id} ({tier}): {e}")

        tasks_list = [
            fetch_and_save(job_id, tier, prompt_template)
            for job_id in JOBS.keys()
            for tier, prompt_template in tiers_data
        ]

        await asyncio.gather(*tasks_list)
        await set_state_timestamp(self.bot.db, "last_ai_cache_time", now)
        print("🎉 Dobowa pula tekstów AI została pomyślnie powiększona!")

    @ai_cache_loop.before_loop
    async def before_ai_cache_loop(self):
        await self.bot.wait_until_ready()

    @commands.command(name="prace", aliases=["praca", "zawody"])
    async def prace(self, ctx):
        current_job = await get_user_job(self.bot.db, ctx.author.id) or "bezrobotny"

        all_courses = ["szkola", "programowanie", "sieci", "cybersec", "analiza_danych", "ai", "silniki_gier",
                       "gamedev"]
        user_quals = set()
        for course_id in all_courses:
            if await has_qualification(self.bot.db, ctx.author.id, course_id):
                user_quals.add(course_id)

        view = StronyPracView(ctx.author.id, current_job, user_quals)
        msg = await ctx.send(embed=view.get_embed(), view=view)
        view.message = msg

    @commands.command(name="pracuj")
    async def pracuj(self, ctx):
        job_id = await get_user_job(self.bot.db, ctx.author.id)
        if not job_id or job_id == 'bezrobotny':
            await ctx.send("❌ Nie masz pracy! Znajdź ją pod `!prace`")
            return

        active_course = await get_active_course(self.bot.db, ctx.author.id)
        if active_course and active_course[1] > time.time():
            pozostalo = int((active_course[1] - time.time()) // 60) + 1
            await ctx.send(
                f"📚 Jesteś teraz zajęty nauką (kurs w toku)! Nie możesz pracować przez najbliższe **{pozostalo} min**.")
            return

        now = time.time()

        levels = await get_development_tree(self.bot.db, ctx.author.id)
        cd_lvl = levels.get("cd_level", 0)
        exp_lvl = levels.get("exp_level", 0)
        money_lvl = levels.get("money_level", 0)

        cooldown_time = 60 - (cd_lvl * 3)

        last_work = self.last_work_time.get(ctx.author.id, 0)
        if now - last_work < cooldown_time:
            remaining_time = math.ceil(cooldown_time - (now - last_work))
            await ctx.send(f"⏳ Odpocznij chwilę! Kolejna praca za **{remaining_time}s**.")
            return

        self.last_work_time[ctx.author.id] = now

        gained_exp = random.randint(70, 120)

        # Mnożnik z drzewka (np. 1.0 dla 0 lvl, 1.5 dla 5 lvl)
        exp_multiplier = 1.0 + (exp_lvl * 0.10)
        gained_exp = int(gained_exp * exp_multiplier)

        exp_item_text = ""
        if exp_lvl > 0:
            exp_item_text += f"\n🧠 Boost z drzewka: **+{exp_lvl * 10}% EXP**"

        if await has_item(self.bot.db, ctx.author.id, "ksiazka"):
            bonus_exp = int(gained_exp * 0.3)
            gained_exp += bonus_exp
            exp_item_text += f"\n📖 Bonus z książki: **+{bonus_exp} EXP** (+30%)!"

        await add_job_level(self.bot.db, ctx.author.id, job_id, gained_exp)
        has_leveled_up = await check_level_up(self.bot.db, ctx.author.id, job_id)

        current_job_level, current_exp = await get_job_level(self.bot.db, ctx.author.id, job_id)
        required_exp = get_required_exp(current_job_level)

        config = JOBS.get(job_id, {"min": 0, "max": 135})
        base_earnings = random.randint(config['min'], config['max'])

        job_level_multiplier = 1.0 + ((current_job_level - 1) * 0.02)

        money_multiplier = 1.0 + (money_lvl * 0.05)

        earnings = int(base_earnings * job_level_multiplier * money_multiplier)

        total_sum_levels = await get_total_sum_job_levels(self.bot.db, ctx.author.id)
        milestones_count = total_sum_levels // 10
        global_milestone_multiplier = 1.0 + (milestones_count * 0.05)

        current_weather = await get_current_weather(self.bot.db)
        weather_mult = get_weather_multiplier(current_weather, job_id)

        earnings = int(earnings * weather_mult * global_milestone_multiplier)

        tier = "low" if current_job_level <= 10 else ("mid" if current_job_level <= 20 else "high")

        ai_flavor_text = await get_random_ai_response(self.bot.db, job_id, tier)
        if not ai_flavor_text:
            ai_flavor_text = "Szef rzucił na Ciebie okiem i pokręcił z niedowierzaniem głową."

        bonus = 0
        item_text = ""
        if job_id == 'żebrak' and await has_item(self.bot.db, ctx.author.id, "czapka"):
            earnings = max(earnings, 20)
            item_text = "\n🎩 Dzięki czapce nikt nie przeszedł obojętnie!"
        elif job_id == 'zmywak' and await has_item(self.bot.db, ctx.author.id, "mop"):
            bonus = int(earnings * 0.1)
            item_text = f"\n🧹 Bonus z mopa: **+{bonus}** monet!"

        if money_lvl > 0:
            item_text += f"\n💵 Algorytm Finansowy zwiększył wypłatę o **+{money_lvl * 5}%**!"

        total_earnings = earnings + bonus
        if total_earnings > 0:
            await add_money(self.bot.db, ctx.author.id, total_earnings)
            final_message = (
                f"{ai_flavor_text}\n\n"
                f"Pracowałeś jako **{job_id.capitalize()}** i zarobiłeś **{earnings}** monet."
                f"{item_text}\n\n"
                f"💰 Razem zarobiono: **{total_earnings}** monet."
            )
        else:
            final_message = "Nikt nie wrzucił ani grosza..."

        embed = discord.Embed(title="💼 Wynik pracy", description=final_message, color=discord.Color.blurple())

        embed.add_field(name="📈 Doświadczenie", value=f"Otrzymano: **+{gained_exp} EXP**{exp_item_text}", inline=True)
        embed.add_field(name="⭐ Poziom zawodowy", value=f"Poziom: **{current_job_level}**", inline=True)
        embed.add_field(name="📊 Postęp EXP", value=f"`{current_exp} / {required_exp} EXP`", inline=False)

        if has_leveled_up:
            bonus_pct = "2%"
            embed.add_field(
                name="🎉 AWANS!",
                value=f"Gratulacje! Wszedłeś na **{current_job_level} poziom** w zawodzie `{job_id}`! Mnożnik: **+{bonus_pct}**!",
                inline=False
            )

        await ctx.send(embed=embed)
        await add_user_stat(self.bot.db, ctx.author.id, "work_count", 1)

    @commands.command(name="wybierz", aliases=["praca_wybierz"])
    async def wybierz(self, ctx, *, job: str = None):
        if not job or job.lower() not in JOBS:
            await ctx.send("❌ Nie ma takiej pracy. Użyj `!prace`, aby zobaczyć dostępne zawody.")
            return

        choice = job.lower()
        job_data = JOBS[choice]
        required_course = job_data.get("req")

        prev_job = job_data.get("prev_job")
        prev_required_level = job_data.get("prev_level", 1)

        if prev_job:
            prev_job_level, _ = await get_job_level(self.bot.db, ctx.author.id, prev_job)
            if prev_job_level < prev_required_level:
                prev_name = prev_job.replace("_", " ").capitalize()
                await ctx.send(
                    f"🔒 Musisz najpierw zdobyć doświadczenie! Wymagany jest **{prev_required_level} poziom** "
                    f"w zawodzie **{prev_name}** (obecnie masz {prev_job_level})."
                )
                return

        if required_course and not await has_qualification(self.bot.db, ctx.author.id, required_course):
            await ctx.send(f"🔒 Nie masz ukończonego kursu: **{required_course}**!")
            return

        current_job = await get_user_job(self.bot.db, ctx.author.id)
        if choice == current_job:
            await ctx.send(f"⚠️ Już pracujesz jako **{choice.capitalize()}**!")
            return

        now = time.time()
        last_change = await get_last_job_change(self.bot.db, ctx.author.id) or 0.0
        time_passed = now - last_change

        if time_passed < self.COOLDOWN_SECONDS and last_change != 0.0:
            balance = await get_balance(self.bot.db, ctx.author.id)
            if balance > 0:
                penalty_amount = int(balance * 0.25)
                remaining_hours = round((self.COOLDOWN_SECONDS - time_passed) / 3600, 1)

                view = ConfirmJobChangeView(self.bot, ctx.author.id, choice, penalty_amount, remaining_hours)
                embed = discord.Embed(
                    title="⚠️ Uwaga: Zerwanie umowy przed czasem!",
                    description=(
                        f"Od ostatniej zmiany pracy minęło za mało czasu (zostało `{remaining_hours}h`).\n\n"
                        f"Czy na pewno chcesz zmienić pracę na **{choice.capitalize()}**?\n"
                        f"Koszt zerwania umowy (25% portfela): **-{penalty_amount} monet**"
                    ),
                    color=discord.Color.gold()
                )
                await ctx.send(embed=embed, view=view)
                return

        await set_job(self.bot.db, ctx.author.id, choice)
        embed = discord.Embed(
            title="✅ Zmiana Pracy",
            description=f"Od teraz pracujesz jako: **{choice.capitalize()}**",
            color=discord.Color.green()
        )
        await ctx.send(embed=embed)




async def setup(bot):
    await bot.add_cog(PraceCog(bot))