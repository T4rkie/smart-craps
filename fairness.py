from dataclasses import dataclass

from scipy.stats import chisquare


@dataclass
class FairnessResult:
    total_observations: int
    counts: list
    chi2: float | None
    p_value: float | None
    status: str
    suspicious: bool


class FairnessAnalyzer:
    def __init__(self, min_observations=60, alpha=0.01):
        self.min_observations = min_observations
        self.alpha = alpha
        self.counts = [0] * 6
        self.roll_pairs = []

    def record(self, die1, die2, source="unknown"):
        die1 = int(die1)
        die2 = int(die2)

        for value in (die1, die2):
            if not 1 <= value <= 6:
                raise ValueError("Die values must be between 1 and 6.")
            self.counts[value - 1] += 1

        self.roll_pairs.append((die1, die2, source))

    def analyze(self):
        total = sum(self.counts)

        if total < self.min_observations:
            return FairnessResult(
                total,
                self.counts.copy(),
                None,
                None,
                f"Collect more data ({total}/{self.min_observations} die results).",
                False,
            )

        expected = [total / 6.0] * 6
        chi2, p_value = chisquare(self.counts, f_exp=expected)
        suspicious = p_value < self.alpha

        if suspicious:
            status = f"Possible bias detected (p={p_value:.4g})."
        else:
            status = f"No strong evidence of bias (p={p_value:.4g})."

        return FairnessResult(
            total,
            self.counts.copy(),
            float(chi2),
            float(p_value),
            status,
            suspicious,
        )

    def reset(self):
        self.counts = [0] * 6
        self.roll_pairs = []
