"""casino.py: a small casino simulator (classes, inheritance, exceptions)."""
import random

from scipy import stats

RED = [1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36]


class InsufficientFundsError(Exception):
    def __str__(self):
        return "Attempting to bet more money than the player has"


class Game:
    """Base class. Each game decides how a round is won and how likely that is."""

    def __init__(self, name, payout):
        self.name = name
        self.payout = payout  # profit per $1 bet when the player wins

    def round_won(self):
        raise NotImplementedError("each game must define round_won")

    def win_prob(self):
        raise NotImplementedError("each game must define win_prob")

    def play(self, bet):
        """Play one round and return the net winnings."""
        if self.round_won():
            return bet * self.payout
        return -bet

    def theoretical_rtp(self):
        """Expected money returned per $1 bet (return to player)."""
        return self.win_prob() * (1 + self.payout)

    def __str__(self):
        return f"{self.name} pays {self.payout}:1"


class Roulette(Game):
    """American wheel: pockets 0 to 36 plus 00 (we call it 37). Bet on red."""

    def __init__(self):
        super().__init__("Roulette (red)", 1)

    def round_won(self):
        return random.choice(range(38)) in RED

    def win_prob(self):
        return len(RED) / 38


class DiceSeven(Game):
    """Roll two dice. The player wins if they add up to 7."""

    def __init__(self):
        super().__init__("Dice (bet on 7)", 4)

    def round_won(self):
        die1 = random.choice([1, 2, 3, 4, 5, 6])
        die2 = random.choice([1, 2, 3, 4, 5, 6])
        return die1 + die2 == 7

    def win_prob(self):
        return 6 / 36


class Player:
    def __init__(self, name, bankroll):
        self.name = name
        self.bankroll = bankroll
        self.history = []  # net winnings of every round

    def bet(self, game, amount):
        if amount > self.bankroll:
            raise InsufficientFundsError()
        result = game.play(amount)
        self.bankroll += result
        self.history.append(result)
        return result

    def __str__(self):
        return f"{self.name}: ${self.bankroll}"


def simulate(game, rounds, bet=10, seed=369):
    """Bet the same amount every round. Return the money returned per $1 bet."""
    random.seed(seed)
    player = Player("sim", bet * rounds)
    returns = []
    for i in range(rounds):
        result = player.bet(game, bet)
        returns.append(1 + result / bet)
    return returns


def analyze(returns, theory):
    """Compare the simulated RTP to theory using scipy.stats."""
    rtp = sum(returns) / len(returns)
    low, high = stats.t.interval(0.95, len(returns) - 1, loc=rtp, scale=stats.sem(returns))
    p_value = stats.ttest_1samp(returns, theory).pvalue
    return rtp, low, high, p_value
