import discord
from discord.ext import commands
from datapogodabase import get_dev_points, add_dev_points, add_tree_level, get_development_tree


class SklepRozwojuView(discord.ui.View):
    def __init__(self, author_id: int, user_dp: int, levels: dict):
        super().__init__(timeout=60)
        self.author_id = author_id
        self.user_dp = user_dp
        self.levels = levels  # słownik z poziomami gracza np. {"cd_level": 1, ...}

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author_id:
            await interaction.response.send_message("❌ To nie Twoje menu rozwoju!", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Kup: Redukcja Cooldownu", style=discord.ButtonStyle.green, custom_id="buy_cooldown")
    async def buy_cooldown(self, interaction: discord.Interaction, button: discord.ui.Button):
        db = interaction.client.db
        user_id = interaction.user.id
        current_level = self.levels.get("cd_level", 0)

        if current_level >= 5:
            await interaction.response.send_message("⚠️ To ulepszenie ma już maksymalny 5. poziom!", ephemeral=True)
            return

        cost = 20 * (current_level + 1)
        current_dp = await get_dev_points(db, user_id)
        if current_dp < cost:
            await interaction.response.send_message(f"❌ Masz za mało punktów! Potrzebujesz **{cost} DP**.",
                                                    ephemeral=True)
            return

        await add_dev_points(db, user_id, -cost)
        await add_tree_level(db, user_id, "cd_level", 1)
        self.levels["cd_level"] += 1

        await interaction.response.send_message(
            f"✅ Awansowano **Redukcję Cooldownu** na poziom **{self.levels['cd_level']}/5**! (Teraz: -{self.levels['cd_level'] * 3}s)",
            ephemeral=True)

    @discord.ui.button(label="Kup: Boost EXP", style=discord.ButtonStyle.blurple, custom_id="buy_exp")
    async def buy_exp(self, interaction: discord.Interaction, button: discord.ui.Button):
        db = interaction.client.db
        user_id = interaction.user.id
        current_level = self.levels.get("exp_level", 0)

        if current_level >= 5:
            await interaction.response.send_message("⚠️ To ulepszenie ma już maksymalny 5. poziom!", ephemeral=True)
            return

        cost = 20 * (current_level + 1)
        current_dp = await get_dev_points(db, user_id)
        if current_dp < cost:
            await interaction.response.send_message(f"❌ Masz za mało punktów! Potrzebujesz **{cost} DP**.",
                                                    ephemeral=True)
            return

        await add_dev_points(db, user_id, -cost)
        await add_tree_level(db, user_id, "exp_level", 1)
        self.levels["exp_level"] += 1

        await interaction.response.send_message(
            f"✅ Awansowano **Optymalizacja Mózgu** na poziom **{self.levels['exp_level']}/5**! (Boost EXP: +{self.levels['exp_level'] * 10}%)",
            ephemeral=True)

    @discord.ui.button(label="Kup: Algorytm Finansowy", style=discord.ButtonStyle.green, custom_id="buy_money")
    async def buy_money(self, interaction: discord.Interaction, button: discord.ui.Button):
        db = interaction.client.db
        user_id = interaction.user.id
        current_level = self.levels.get("money_level", 0)

        if current_level >= 5:
            await interaction.response.send_message("⚠️ To ulepszenie ma już maksymalny 5. poziom!", ephemeral=True)
            return

        cost = 25 * (current_level + 1)
        current_dp = await get_dev_points(db, user_id)
        if current_dp < cost:
            await interaction.response.send_message(f"❌ Masz za mało punktów! Potrzebujesz **{cost} DP**.",
                                                    ephemeral=True)
            return

        await add_dev_points(db, user_id, -cost)
        await add_tree_level(db, user_id, "money_level", 1)
        self.levels["money_level"] += 1

        await interaction.response.send_message(
            f"✅ Awansowano **Algorytm Finansowy** na poziom **{self.levels['money_level']}/5**! (Zarobki: +{self.levels['money_level'] * 5}%)",
            ephemeral=True)

    @discord.ui.button(label="Kup: Pasywny Generator DP", style=discord.ButtonStyle.blurple, custom_id="buy_dp")
    async def buy_dp(self, interaction: discord.Interaction, button: discord.ui.Button):
        db = interaction.client.db
        user_id = interaction.user.id
        current_level = self.levels.get("getting_points_level", 0)

        if current_level >= 5:
            await interaction.response.send_message("⚠️ To ulepszenie ma już maksymalny 5. poziom!", ephemeral=True)
            return

        cost = 50 * (current_level + 1)
        current_dp = await get_dev_points(db, user_id)
        if current_dp < cost:
            await interaction.response.send_message(f"❌ Masz za mało punktów! Potrzebujesz **{cost} DP**.",
                                                    ephemeral=True)
            return

        await add_dev_points(db, user_id, -cost)
        await add_tree_level(db, user_id, "getting_points_level", 1)
        self.levels["getting_points_level"] += 1

        # TUTAJ ZMIANA: Dodajemy wskazówkę TYLKO przy zakupie pierwszego poziomu
        wskazowka = ""
        if self.levels["getting_points_level"] == 1:
            wskazowka = "\n\n💡 **Krok 2:** Wpisz teraz komendę `!odbierz` na czacie, aby fizycznie uruchomić generator!"

        await interaction.response.send_message(
            f"✅ Awansowano **Pasywny Generator DP** na poziom **{self.levels['getting_points_level']}/5**! (Stawka: {self.levels['getting_points_level']} DP/h){wskazowka}",
            ephemeral=True)


class SklepRozwojuCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="skleprozwoju", aliases=["devshop"])
    async def skleprozwoju(self, ctx):
        db = self.bot.db
        user_id = ctx.author.id

        user_dp = await get_dev_points(db, user_id)
        user_levels = await get_development_tree(db, user_id)

        embed = discord.Embed(
            title="💻 Sklep Rozwoju (IT / DevShop)",
            description=f"Twoje Punkty Rozwoju: **{user_dp} DP**\n\nWydawaj punkty zdobywane z codziennego kodowania na trwałe pasywki!",
            color=discord.Color.blue()
        )

        cd_lvl = user_levels.get("cd_level", 0)
        exp_lvl = user_levels.get("exp_level", 0)
        money_lvl = user_levels.get("money_level", 0)
        dp_lvl = user_levels.get("getting_points_level", 0)

        embed.add_field(
            name=f"⚡ Redukcja Cooldownu [{cd_lvl}/5]",
            value=f"Efekt: `-{cd_lvl * 3}s` | Następny koszt: **{20 * (cd_lvl + 1)} DP**\n*Skraca czas oczekiwania między pracami.*",
            inline=False
        )
        embed.add_field(
            name=f"📈 Optymalizacja Mózgu (Boost EXP) [{exp_lvl}/5]",
            value=f"Efekt: `+{exp_lvl * 10}%` | Następny koszt: **{20 * (exp_lvl + 1)} DP**\n*Zwiększa zdobywany EXP z pracy.*",
            inline=False
        )
        embed.add_field(
            name=f"💵 Algorytm Finansowy [{money_lvl}/5]",
            value=f"Efekt: `+{money_lvl * 5}%` | Następny koszt: **{25 * (money_lvl + 1)} DP**\n*Zwiększa bazowe zarobki monetarne.*",
            inline=False
        )
        embed.add_field(
            name=f"🚀 Pasywny Generator DP [{dp_lvl}/5]",
            value=f"Efekt: `{dp_lvl} DP/h` | Następny koszt: **{50 * (dp_lvl + 1)} DP**\n*Pasywnie generuje Punkty Rozwoju.*",
            inline=False
        )

        view = SklepRozwojuView(user_id, user_dp, user_levels)
        await ctx.send(embed=embed, view=view)


async def setup(bot):
    await bot.add_cog(SklepRozwojuCog(bot))