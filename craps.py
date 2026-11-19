"""craps.py: pass-line craps for the Smart Craps project.

Rolls come in from outside one at a time (camera, keyboard or Dice.roll),
so the same game works for the live demo and for simulations.
"""
import random

from casino import Game, InsufficientFundsError

FAIR_FACES = (1, 2, 3, 4, 5, 6)
RIGGED_FACES = (1, 1, 2, 3, 4, 6)  # our demo die: the 5 is covered so it shows a 1
POINTS = (4, 5, 6, 8, 9, 10)


class CrapsError(Exception):
    """Base class for errors in this module."""


class InvalidRollError(CrapsError):
    def __init__(self, die1, die2):
        self.die1 = die1
        self.die2 = die2

    def __str__(self):
        return f"Dice must show 1 to 6, got {self.die1} and {self.die2}"


class InvalidBetError(CrapsError):
    """The bet is zero or negative."""


class RoundError(CrapsError):
    """A roll or bet came at the wrong time in the round."""


def check_roll(die1, die2):
    """Raise InvalidRollError unless both dice show 1 to 6."""
    if die1 not in FAIR_FACES or die2 not in FAIR_FACES:
        raise InvalidRollError(die1, die2)


def pass_line_win_probability(p):
    """Chance the pass line wins, given p[total] for totals 2 to 12.

    Once a point is set only the point or a 7 ends the round,
    so the point comes first with chance p[point] / (p[point] + p[7]).
    """
    natural = p[7] + p[11]
    made_point = sum(p[x] * p[x] / (p[x] + p[7]) for x in POINTS)
    return natural + made_point


class Dice:
    """A pair of dice. Each die is the tuple of its six faces."""

    def __init__(self, faces1=FAIR_FACES, faces2=FAIR_FACES):
        self.faces1 = faces1
        self.faces2 = faces2

    def roll(self):
        return random.choice(self.faces1), random.choice(self.faces2)

    def total_probabilities(self):
        """Chance of each total 2 to 12, by listing all 36 face pairs."""
        totals = [a + b for a in self.faces1 for b in self.faces2]
        probs = {}
        for t in range(2, 13):
            probs[t] = totals.count(t) / len(totals)
        return probs

    def __str__(self):
        return f"Dice {self.faces1} and {self.faces2}"


class CrapsGame:
    """One player betting the pass line."""

    def __init__(self, bankroll=1000):
        self.bankroll = bankroll
        self.bet = 0
        self.point = None
        self.history = []  # one result dict per finished round

    def in_round(self):
        return self.bet > 0

    def start_round(self, bet):
        if self.in_round():
            raise RoundError("Finish the current round first")
        if bet <= 0:
            raise InvalidBetError("Bet must be more than $0")
        if bet > self.bankroll:
            raise InsufficientFundsError()
        self.bet = bet
        self.bankroll -= bet

    def process_roll(self, die1, die2):
        """Apply one roll and return what happened as a dict."""
        check_roll(die1, die2)
        if not self.in_round():
            raise RoundError("Start a round before rolling")

        total = die1 + die2
        if self.point is None:  # come-out roll
            if total in (7, 11):
                return self._finish("win", total, f"Natural {total}, you win!")
            if total in (2, 3, 12):
                return self._finish("loss", total, f"Craps {total}, you lose.")
            self.point = total
            return {"outcome": "point", "total": total, "point": total,
                    "message": f"Point is {total}. Roll it again before a 7."}

        if total == self.point:
            return self._finish("win", total, f"Made the point {total}, you win!")
        if total == 7:
            return self._finish("loss", total, "Seven out, you lose.")
        return {"outcome": "roll again", "total": total, "point": self.point,
                "message": f"Rolled {total}. Point is still {self.point}."}

    def play_round(self, bet, dice):
        """Bet, then roll the dice until the round ends. Return the last result."""
        self.start_round(bet)
        result = self.process_roll(*dice.roll())
        while result["outcome"] not in ("win", "loss"):
            result = self.process_roll(*dice.roll())
        return result

    def _finish(self, outcome, total, message):
        if outcome == "win":
            self.bankroll += 2 * self.bet  # stake back plus 1:1 winnings
        result = {"outcome": outcome, "total": total, "point": self.point,
                  "bet": self.bet, "message": message}
        self.history.append(result)
        self.bet = 0
        self.point = None
        return result

    def wins(self):
        return len(list(filter(lambda r: r["outcome"] == "win", self.history)))

    def losses(self):
        return len(self.history) - self.wins()

    def __str__(self):
        point = "off" if self.point is None else self.point
        return f"Bankroll ${self.bankroll}, point {point}, W/L {self.wins()}/{self.losses()}"


class PassLine(Game):
    """The pass-line bet as a casino.Game, so the lightning talk's
    simulate() and analyze() work on craps unchanged."""

    def __init__(self, dice=None):
        super().__init__("Craps (pass line)", 1)
        if dice is None:
            dice = Dice()
        self.dice = dice

    def round_won(self):
        return CrapsGame(1).play_round(1, self.dice)["outcome"] == "win"

    def win_prob(self):
        return pass_line_win_probability(self.dice.total_probabilities())
