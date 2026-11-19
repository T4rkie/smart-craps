import pytest

from casino import InsufficientFundsError, analyze, simulate
from craps import (RIGGED_FACES, CrapsGame, Dice, InvalidBetError, InvalidRollError,
                   PassLine, RoundError)
from strategies import compare, flat, martingale


@pytest.fixture
def game():
    return CrapsGame(1000)


@pytest.fixture
def started(game):
    game.start_round(50)
    return game


class ScriptedDice:
    """Hands out a fixed list of rolls, so a test knows every roll in advance."""

    def __init__(self, rolls):
        self.rolls = iter(rolls)

    def roll(self):
        return next(self.rolls)


def test_natural_wins(game):
    for roll in [(3, 4), (5, 6)]:
        game.start_round(50)
        assert game.process_roll(*roll)["outcome"] == "win"
    assert game.bankroll == 1100


def test_craps_loses(game):
    for roll in [(1, 1), (1, 2), (6, 6)]:
        game.start_round(50)
        assert game.process_roll(*roll)["outcome"] == "loss"
    assert game.bankroll == 850


def test_point_made(started):
    assert started.process_roll(2, 2)["outcome"] == "point"
    assert started.process_roll(6, 5)["outcome"] == "roll again"  # 11 does nothing after the point
    assert started.process_roll(1, 3)["outcome"] == "win"
    assert started.bankroll == 1050
    assert started.point is None


def test_seven_out(started):
    started.process_roll(4, 4)
    assert started.process_roll(2, 5)["outcome"] == "loss"
    assert started.bankroll == 950


def test_bet_more_than_bankroll(game):
    with pytest.raises(InsufficientFundsError):
        game.start_round(5000)


def test_bad_bets_and_rolls(game, started):
    with pytest.raises(InvalidBetError):
        CrapsGame(100).start_round(0)
    with pytest.raises(RoundError):
        CrapsGame(100).process_roll(3, 4)  # no bet yet
    with pytest.raises(RoundError):
        started.start_round(10)  # round already going
    with pytest.raises(InvalidRollError):
        started.process_roll(0, 7)  # e.g. the camera misread a die


def test_bankroll_matches_history(game):
    for _ in range(100):
        game.play_round(10, Dice())
    net = sum(r["bet"] if r["outcome"] == "win" else -r["bet"] for r in game.history)
    assert game.bankroll == 1000 + net
    assert game.wins() + game.losses() == 100


def test_play_round_uses_any_dice(game):
    result = game.play_round(10, ScriptedDice([(3, 3), (1, 1), (2, 4)]))
    assert result["outcome"] == "win" and result["point"] == 6


def test_fair_theory_is_244_over_495():
    assert abs(PassLine().win_prob() - 244 / 495) < 1e-12


def test_simulation_agrees_with_theory():
    game = PassLine()
    rtp, low, high, p_value = analyze(simulate(game, 20000), game.theoretical_rtp())
    assert low < game.theoretical_rtp() < high
    assert p_value > 0.01


def test_rigged_die():
    dice = Dice(RIGGED_FACES)
    assert abs(sum(dice.total_probabilities().values()) - 1) < 1e-12
    assert all(dice.roll()[0] != 5 for _ in range(500))
    assert PassLine(dice).win_prob() != PassLine().win_prob()


def test_strategies():
    assert flat(40, False, 10) == 10
    assert martingale(40, False, 10) == 80
    assert martingale(40, True, 10) == 10
    for mean, low, high, broke in compare({"flat": flat, "martingale": martingale},
                                          Dice(), sessions=200).values():
        assert low <= mean <= high and 0 <= broke <= 1
