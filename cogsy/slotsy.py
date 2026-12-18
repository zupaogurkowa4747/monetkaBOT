import asyncio
import random
import discord
from discord.ext import commands

from datapogodabase import get_balance, add_money, add_user_stat


class ChangeStakeModal(discord.ui.Modal, title="Zmień stawkę slotów"):
    stawka_input = discord.ui.TextInput(
        label="Nowa stawka",
        placeholder="Wpisz kwotę (np. 50)...",
        min_length=1,
        max_length=10,
        required=True
    )

    def __init__(self, slots_view):
        super().__init__()
        self.slots_view = slots_view

    async def on_submit(self, interaction: discord.Interaction):
        try:
            new_stawka = int(self.stawka_input.value)
        except ValueError:
            await interaction.response.send_message("❌ Musisz podać poprawną liczbę całkowitą!", ephemeral=True)
            return

        if new_stawka <= 0:
            await interaction.response.send_message("❌ Stawka musi być większa od 0!", ephemeral=True)
            return

        self.slots_view.stawka = new_stawka
        self.slots_view.free_spins = 0  # Resetujemy darmowe spiny przy zmianie stawki
        await interaction.response.defer()
        await self.slots_view.do_spin(interaction)


class SlotsView(discord.ui.View):
    def __init__(self, bot, ctx, stawka):
        super().__init__(timeout=60)
        self.bot = bot
        self.ctx = ctx
        self.stawka = stawka
        self.user_id = ctx.author.id
        self.message = None
        self.free_spins = 0  # Licznik darmowych spinów gracza

    @property
    def db(self):
        return self.bot.db

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "❌ To nie Twoja gra! Wpisz `!sloty <stawka>`, aby uruchomić własną maszynę.", ephemeral=True)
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

    async def do_spin(self, interaction: discord.Interaction = None):
        # Sprawdzamy czy gracz ma darmowy spin
        is_free = self.free_spins > 0

        if is_free:
            self.free_spins -= 1
            self.free_spins = max(0, self.free_spins)
            aktualna_stawka = 0
        else:
            aktualna_stawka = self.stawka
            balance = await get_balance(self.db, self.user_id)

            if balance < aktualna_stawka:
                msg_content = f"💸 Nie masz tyle kasy! Masz tylko **{balance:,} monet**, a stawka to **{aktualna_stawka:,}**."
                if interaction and interaction.response.is_done():
                    await interaction.followup.send(msg_content, ephemeral=True)
                elif interaction:
                    await interaction.response.send_message(msg_content, ephemeral=True)
                else:
                    await self.ctx.send(msg_content)
                return

            await add_money(self.db, self.user_id, -aktualna_stawka)
            await add_user_stat(self.db, self.user_id, "slots_count", 1)

        symbole = ['🍒', '🍋', '🔔', '💎', '7️⃣', '🎁']
        wagi = [30, 23, 20, 14, 8, 5]

        mnozniki_trzy = {
            '🍒': 2,
            '🍋': 5,
            '🔔': 10,
            '💎': 40,
            '7️⃣': 200
        }

        mnozniki_pary = {
            '🍒': 0.6,
            '🍋': 1.0,
            '🔔': 1.2,
            '💎': 2.0,
            '7️⃣': 4.0,
        }

        # Blokujemy przyciski na czas kręcenia
        for child in self.children:
            child.disabled = True
        if self.message:
            await self.message.edit(view=self)

        info_tekst = f"Darmowy Spin! 🎁" if is_free else f"Stawka: **{aktualna_stawka:,} monet**"

        embed = discord.Embed(
            title="🎰 Kasyno — Jednoręki Bandyta",
            description=f"{info_tekst}\n\n**Bębny idą w ruch...**\n\n| 🎰 | 🎰 | 🎰 |",
            color=discord.Color.gold()
        )
        if self.message:
            await self.message.edit(embed=embed, view=self)

        await asyncio.sleep(0.4)

        # Losowanie bębnów
        st, nd, rd = random.choices(symbole, weights=wagi, k=3)

        prezenty_count = [st, nd, rd].count('🎁')

        wygrana = 0
        bonus_info = ""

        if prezenty_count == 2:
            zdobyte_fs = 3
            self.free_spins += zdobyte_fs
            bonus_info = f"\n🎁 **TRAFIŁEŚ 2 PREZENTY! Zyskujesz +{zdobyte_fs} Darmowe Spiny!**"
        elif prezenty_count == 3:
            zdobyte_fs = 15
            bonus_monety = self.stawka * 50
            wygrana += bonus_monety
            self.free_spins += zdobyte_fs
            bonus_info = f"\n🎁 **ULTRA SKRZYNIA! 3 PREZENTY! +{zdobyte_fs} Spinów i +{bonus_monety:,} monet na start!**"
            kolor = discord.Color.purple()

        # Warunki wygranej
        if st == nd == rd:
            if st == '🎁':
                opis = f"{info_tekst}{bonus_info}\n\n🎉 **ULTRA BONUS! Trzy Prezenty!**\n\n| 🎁 | 🎁 | 🎁 |\n\n📦 Otrzymujesz mnóstwo darmowych spinów!"
                kolor = discord.Color.purple()
            else:
                mnoznik = mnozniki_trzy[st]
                wygrana = int(self.stawka * mnoznik)
                opis = f"{info_tekst}{bonus_info}\n\n🎉 **JACKPOT! Trzy takie same symbole!**\n\n| {st} | {nd} | {rd} |\n\n💰 Wygrywasz **{wygrana:,} monet** ({mnoznik}x)!"
                kolor = discord.Color.green()

        elif st == nd or st == rd or nd == rd:
            if st == nd or st == rd:
                pair_symbol = st
            else:
                pair_symbol = nd

            mnoznik = mnozniki_pary.get(pair_symbol, 0.8)
            wygrana = int(self.stawka * mnoznik)

            # Gwarancja minimalnej monety przy parach, jeśli stawka pozwala
            if wygrana == 0 and mnoznik > 0 and self.stawka > 0:
                wygrana = 1

            opis = f"{info_tekst}{bonus_info}\n\n✨ **Trafiona para ({pair_symbol})!**\n\n| {st} | {nd} | {rd} |\n\n💰 Zwrot: **{wygrana:,} monet** ({mnoznik}x)!"
            kolor = discord.Color.blue()
        else:
            opis = f"{info_tekst}\n\n😢 **Przegrana! Maszyna zabiera stawkę.**\n\n| {st} | {nd} | {rd} |\n\n💸 Straciłeś **{aktualna_stawka:,} monet**."
            kolor = discord.Color.red()

        if wygrana > 0:
            await add_money(self.db, self.user_id, wygrana)

        for child in self.children:
            child.disabled = False

        if self.free_spins > 0:
            self.spin_again.label = f"Darmowy Spin ({self.free_spins})"
            self.spin_again.style = discord.ButtonStyle.green
        else:
            self.spin_again.label = "Zakręć ponownie"
            self.spin_again.style = discord.ButtonStyle.blurple

        embed = discord.Embed(
            title="🎰 Wynik Losowania",
            description=opis,
            color=kolor
        )
        if self.message:
            await self.message.edit(embed=embed, view=self)

    @discord.ui.button(label="Zakręć ponownie", style=discord.ButtonStyle.blurple, emoji="🔄")
    async def spin_again(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        await self.do_spin(interaction)

    @discord.ui.button(label="Zmień stawkę", style=discord.ButtonStyle.grey, emoji="⚙️")
    async def change_stake(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ChangeStakeModal(self))


class SlotsCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @property
    def db(self):
        return self.bot.db

    @commands.command(name="slots", aliases=["sloty"])
    async def slots(self, ctx, stawka: int = None):
        if not stawka or stawka <= 0:
            await ctx.send("❌ Podaj poprawną stawkę! Przykład: `!sloty 100`")
            return
        if stawka < 50:
            await ctx.send("❌ Minimalna stawka tej gry to 50.")
            return

        user_id = ctx.author.id
        balance = await get_balance(self.db, user_id)

        if balance < stawka:
            await ctx.send(f"💸 Nie masz tyle kasy! Masz tylko **{balance:,} monet**.")
            return

        view = SlotsView(self.bot, ctx, stawka)
        msg = await ctx.send("🎰 Uruchamianie maszyny losującej...", view=view)
        view.message = msg

        await view.do_spin()


async def setup(bot):
    await bot.add_cog(SlotsCog(bot))