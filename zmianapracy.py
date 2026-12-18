import discord
from datapogodabase import add_money, set_job

class ConfirmJobChangeView(discord.ui.View):
    def __init__(self, bot, user_id, choice, penalty_amount, remaining_hours):
        super().__init__(timeout=30)
        self.bot = bot
        self.user_id = user_id
        self.choice = choice
        self.penalty_amount = penalty_amount
        self.remaining_hours = remaining_hours

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ To nie Twoje menu!", ephemeral=True)
            return False
        return True

    async def on_timeout(self):
        for child in self.children:
            child.disabled = True

    @discord.ui.button(label="Zapłać karę i zmień", style=discord.ButtonStyle.danger, emoji="💸")
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        await add_money(self.bot.db, self.user_id, -self.penalty_amount)
        await set_job(self.bot.db, self.user_id, self.choice)

        embed = discord.Embed(
            title="✅ Praca zmieniona (z karą)",
            description=(
                f"Pobrano **{self.penalty_amount}** monet kary (25%).\n"
                f"Od teraz pracujesz jako: **{self.choice.capitalize()}**"
            ),
            color=discord.Color.red()
        )
        for child in self.children:
            child.disabled = True

        await interaction.response.edit_message(embed=embed, view=self)
        self.stop()

    @discord.ui.button(label="Anuluj", style=discord.ButtonStyle.secondary, emoji="❌")
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="❌ Anulowano zmianę pracy",
            description="Zachowujesz swoją obecną pracę oraz pieniądze.",
            color=discord.Color.dark_grey()
        )
        for child in self.children:
            child.disabled = True

        await interaction.response.edit_message(embed=embed, view=self)
        self.stop()