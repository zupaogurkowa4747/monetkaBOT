import random
import discord
from discord.ext import commands
from datapogodabase import get_balance, add_money, add_user_stat

figures = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']


def calculate_points(hand: list[str]) -> int:
    hand_sum = 0
    ases = 0

    for card in hand:
        if card in ['2', '3', '4', '5', '6', '7', '8', '9', '10']:
            hand_sum += int(card)
        elif card in ["J", "Q", "K"]:
            hand_sum += 10
        elif card == "A":
            hand_sum += 11
            ases += 1

    while hand_sum > 21 and ases > 0:
        hand_sum -= 10
        ases -= 1

    return hand_sum


class BlackJackView(discord.ui.View):
    def __init__(self, bot, cog, user_id: int, bet: int, deck: list[str]):
        super().__init__(timeout=60.0)
        self.bot = bot
        self.cog = cog
        self.user_id = user_id
        self.bet = bet
        self.deck = deck
        self.message: discord.Message = None

        self.player_hand = [self.deck.pop(), self.deck.pop()]
        self.dealer_hand = [self.deck.pop()]

    def end_session(self):
        self.cog.active_games.discard(self.user_id)
        self.stop()

    def format_cards(self, cards: list[str]) -> str:
        return " ".join([f"`[{k}]`" for k in cards])

    def create_embed(self, title: str, description: str, color: discord.Color, finished: bool = False):
        player_pts = calculate_points(self.player_hand)
        dealer_pts = calculate_points(self.dealer_hand)

        embed = discord.Embed(title=title, description=description, color=color)
        embed.add_field(
            name=f"👤 Twoje karty ({player_pts} pkt)",
            value=self.format_cards(self.player_hand),
            inline=False
        )

        dealer_title = f"🎰 Karty Krupiera ({dealer_pts} pkt)" if finished else "🎰 Karty Krupiera"
        embed.add_field(
            name=dealer_title,
            value=self.format_cards(self.dealer_hand),
            inline=False
        )
        embed.set_footer(text=f"Stawka w grze: {self.bet} monet")
        return embed

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ To nie jest Twoja gra w Blackjacka!", ephemeral=True)
            return False
        return True

    async def on_timeout(self):
        for child in self.children:
            child.disabled = True

        db = self.bot.db
        await add_user_stat(db, self.user_id, "bj_lose_count", 1)
        await db.execute(
            "UPDATE minigames_count SET bj_profit = bj_profit - ? WHERE user_id = ?",
            (self.bet, self.user_id)
        )
        await db.commit()

        embed = self.create_embed(
            title="⏰ Czas minął!",
            description=f"Gra została zakończona z powodu braku aktywności. Straciłeś **{self.bet}** monet.",
            color=discord.Color.dark_grey(),
            finished=True
        )
        if self.message:
            await self.message.edit(embed=embed, view=self)

        self.end_session()

    async def update_stats_and_profit(self, profit_change: int, win_amount_for_max: int = 0):
        db = self.bot.db

        # Aktualizacja ogólnego bilansu (profitu) w bazie
        await db.execute(
            "UPDATE minigames_count SET bj_profit = bj_profit + ? WHERE user_id = ?",
            (profit_change, self.user_id)
        )

        # Sprawdzenie i aktualizacja największej wygranej (max win)
        if win_amount_for_max > 0:
            async with db.execute("SELECT bj_max_win FROM minigames_count WHERE user_id = ?",
                                  (self.user_id,)) as cursor:
                row = await cursor.fetchone()
                current_max = row[0] if row else 0

            if win_amount_for_max > current_max:
                await db.execute(
                    "UPDATE minigames_count SET bj_max_win = ? WHERE user_id = ?",
                    (win_amount_for_max, self.user_id)
                )
        await db.commit()

    async def finish_game(self, interaction: discord.Interaction):
        for child in self.children:
            child.disabled = True

        player_pts = calculate_points(self.player_hand)

        while calculate_points(self.dealer_hand) < 17:
            self.dealer_hand.append(self.deck.pop())

        dealer_pts = calculate_points(self.dealer_hand)
        db = self.bot.db

        if dealer_pts > 21 or player_pts > dealer_pts:
            win_amount = self.bet * 2
            net_profit = self.bet  # Czysty zysk na plusie

            await add_money(db, self.user_id, win_amount)
            await add_user_stat(db, self.user_id, "bj_win_count", 1)
            await self.update_stats_and_profit(net_profit, net_profit)

            title = "🎉 Krupier przekroczył 21! Wygrywasz!" if dealer_pts > 21 else "🎉 Wygrałeś!"
            desc = f"Wygrywasz **{win_amount}** monet!"
            embed = self.create_embed(title=title, description=desc, color=discord.Color.green(), finished=True)

        elif player_pts < dealer_pts:
            net_loss = -self.bet
            await add_user_stat(db, self.user_id, "bj_lose_count", 1)
            await self.update_stats_and_profit(net_loss, 0)

            embed = self.create_embed(
                title="❌ Krupier wygrywa!",
                description=f"Krupier zdobył {dealer_pts} pkt, a Ty {player_pts} pkt. Przegrywasz **{self.bet}** monet.",
                color=discord.Color.red(),
                finished=True
            )
        else:
            await add_money(db, self.user_id, self.bet)
            await add_user_stat(db, self.user_id, "bj_draw_count", 1)
            # Remis nie zmienia bilansu (profit 0)

            embed = self.create_embed(
                title="🤝 Remis!",
                description=f"Oboje macie po {player_pts} pkt. Twoja stawka (**{self.bet}** monet) wraca do Ciebie.",
                color=discord.Color.gold(),
                finished=True
            )

        await interaction.response.edit_message(embed=embed, view=self)
        self.end_session()

    @discord.ui.button(label="Dobierz (Hit)", style=discord.ButtonStyle.green, emoji="🃏")
    async def hit_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.player_hand.append(self.deck.pop())
        player_pts = calculate_points(self.player_hand)

        if player_pts > 21:
            for child in self.children:
                child.disabled = True

            db = self.bot.db
            net_loss = -self.bet
            await add_user_stat(db, self.user_id, "bj_lose_count", 1)
            await self.update_stats_and_profit(net_loss, 0)

            embed = self.create_embed(
                title="💥 Przekroczono 21! Przegrałeś!",
                description=f"Twój wynik to **{player_pts} pkt**. Straciłeś **{self.bet}** monet.",
                color=discord.Color.red(),
                finished=True
            )
            await interaction.response.edit_message(embed=embed, view=self)
            self.end_session()
        elif player_pts == 21:
            await self.finish_game(interaction)
        else:
            embed = self.create_embed(
                title="🃏 Gra w Blackjacka",
                description="Co chcesz teraz zrobić?",
                color=discord.Color.blue()
            )
            await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="Pasuj (Stand)", style=discord.ButtonStyle.red, emoji="🛑")
    async def stand_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.finish_game(interaction)


class Blackjack(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.active_games = set()

    @commands.command(name="blackjack", aliases=["bj"])
    async def blackjack(self, ctx, bet: str = None):
        if bet is None:
            await ctx.send("❌ Podaj stawkę! Przykład: `!bj 500` lub `!bj all`")
            return

        if ctx.author.id in self.active_games:
            await ctx.send("❌ Masz już aktywną grę w Blackjacka! Dokończ ją przed rozpoczęciem nowej.")
            return

        balance = await get_balance(self.bot.db, ctx.author.id)

        if bet.lower() in ["all", "max"]:
            bet_amount = balance
        else:
            try:
                bet_amount = int(bet)
            except ValueError:
                await ctx.send("❌ Podaj poprawną kwotę lub wpisz `!bj all`!")
                return

        if bet_amount < 200:
            await ctx.send("Podaj większą stawkę! Minimalne wejście to 200!")
            return

        if balance < bet_amount:
            await ctx.send(f"💸 Nie masz tyle kasy! Twój balans to: **{balance}** monet.")
            return

        self.active_games.add(ctx.author.id)
        await add_money(self.bot.db, ctx.author.id, -bet_amount)

        deck = figures * 4 * 4
        random.shuffle(deck)

        view = BlackJackView(self.bot, self, ctx.author.id, bet_amount, deck)

        # Obsługa naturalnego Blackjacka na start
        if calculate_points(view.player_hand) == 21:
            win_amount = int(bet_amount * 2.5)
            net_profit = int(bet_amount * 1.5)

            db = self.bot.db
            await add_money(db, ctx.author.id, win_amount)
            await add_user_stat(db, ctx.author.id, "bj_win_count", 1)

            # Aktualizacja zysku i max win w cogsie/bazy
            await view.update_stats_and_profit(net_profit, net_profit)

            embed = view.create_embed(
                title="🔥 BLACKJACK!",
                description=f"Trafiłeś 21 punktów na start! Wygrywasz **{win_amount}** monet!",
                color=discord.Color.gold(),
                finished=True
            )
            await add_user_stat(db, ctx.author.id, "bj_win_count", 1)
            await ctx.send(embed=embed)
            self.active_games.discard(ctx.author.id)
            return

        embed = view.create_embed(
            title="🃏 Gra w Blackjacka",
            description="Rozpoczęto grę! Wybierz opcję za pomocą przycisków poniżej.",
            color=discord.Color.blue()
        )

        msg = await ctx.send(embed=embed, view=view)
        view.message = msg


async def setup(bot):
    await bot.add_cog(Blackjack(bot))