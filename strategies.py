"""strategies.py: compare betting strategies over many simulated craps sessions."""
import random

from scipy import stats

from craps import RIGGED_FACES, CrapsGame, Dice


def flat(last_bet, won, base):
    """Bet the same amount every round."""
    return base


def martingale(last_bet, won, base):
    """Double the bet after a loss, go back to the base bet after a win."""
    return base if won else last_bet * 2


def play_session(strategy, dice, bankroll=1000, base=10, rounds=200):
    """Play up to `rounds` rounds or until broke. Return the final bankroll."""
    game = CrapsGame(bankroll)
    bet, won = base, True
    for _ in range(rounds):
        bet = min(strategy(bet, won, base), game.bankroll)
        if bet <= 0:
            break
        won = game.play_round(bet, dice)["outcome"] == "win"
    return game.bankroll


def summarize(finals):
    """Average final bankroll, its 95% confidence interval, and the share that went broke."""
    mean = sum(finals) / len(finals)
    low, high = stats.t.interval(0.95, len(finals) - 1, loc=mean, scale=stats.sem(finals))
    broke = len(list(filter(lambda b: b == 0, finals))) / len(finals)
    return mean, low, high, broke


def compare(strategies, dice, sessions=2000, bankroll=1000, base=10, rounds=200, seed=369):
    """Run every strategy on the same dice. Return {name: summarize(...)}."""
    random.seed(seed)
    results = {}
    for name, strategy in strategies.items():
        finals = [play_session(strategy, dice, bankroll, base, rounds) for _ in range(sessions)]
        results[name] = summarize(finals)
    return results


def main():
    strategies = {"flat $10": flat, "martingale": martingale}
    for label, dice in [("fair dice", Dice()), ("rigged die", Dice(RIGGED_FACES))]:
        print(f"\n{label}: 2000 sessions, $1000 start, up to 200 rounds")
        for name, (mean, low, high, broke) in compare(strategies, dice).items():
            print(f"  {name:11} average ${mean:7.2f}  95% CI [{low:7.2f}, {high:7.2f}]  went broke {broke:.1%}")


if __name__ == "__main__":
    main()
