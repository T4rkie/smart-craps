# Smart Craps

Final project for M E 369P, Team 9 (Sam Moon, John Shaheen, Tariq Wrensford).

You roll two real dice under a webcam. The program reads the dots, plays pass-line craps with your money, and keeps checking if the dice are fair. We made a taped die (two 1s, no 5) to see if it gets caught.

## What we wanted it to do

- Read real dice with a camera instead of typing numbers in
- Play craps with a bankroll using those rolls
- Catch a rigged die with stats
- Simulate betting strategies to see which ones lose money fastest

## Running it

Needs Python 3.10 or newer.

```bash
pip install -r requirements.txt
python main.py
```

If the webcam doesn't open, change `CAMERA_INDEX` at the top of `main.py` from 0 to 1. On a Mac you have to give Terminal camera access in System Settings. The "SDLApplication is implemented in both" warnings on Mac are fine, ignore them.

It reads best with white dice, black dots, a dark background and the camera pointed straight down.

Space reads the dice. No camera? F rolls fake fair dice and B rolls the fake taped die.

```bash
python strategies.py   # betting strategy sim
pytest -q              # tests
```

## Files

- `main.py` the game window
- `dice_detector.py` finds the dice and counts the dots
- `craps.py` craps rules and money
- `fairness.py` chi-square test on the faces
- `strategies.py` plays thousands of fake games with different bets
- `casino.py` the Game class from our lightning talk
- `history.py` saves rolls to a CSV

## Results

With fair dice you win a pass-line bet about 49% of the time (244/495 exactly). With our taped die it drops to about 45%.

2,000 fake games each, starting with $1,000 and $10 bets:

| Dice | Strategy | Average end | Went broke |
|---|---|---|---|
| Fair | Same $10 every time | $971 | 0% |
| Fair | Double after a loss | $907 | 48% |
| Taped | Same $10 every time | $804 | 0% |
| Taped | Double after a loss | $500 | 70% |

Doubling after a loss doesn't beat the house. You just go broke more often.

One thing we'd still fix: the fairness test adds both dice together, so the fair die can hide the taped one. Checking each die on its own would catch it faster.

## Who did what

- Sam: camera, dice reading, the app screen
- John: stats and the fairness test
- Tariq: craps rules, strategy sim, tests, the slides and the GitHub
