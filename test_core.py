import random

from fairness import FairnessAnalyzer

# The craps rule tests moved to test_craps.py with the new CrapsGame.


def test_bias_detection():
    analyzer = FairnessAnalyzer(60, 0.01)
    for _ in range(50):
        analyzer.record(6, random.randint(1, 6), "test")
    assert analyzer.analyze().suspicious
