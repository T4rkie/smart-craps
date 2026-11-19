# Smart Craps

M E 369P (Application Programming for Engineers) final project, Team 9: Sam Moon, John Shaheen, Tariq Wrensford.

You roll two real dice under a webcam. OpenCV reads the dots, the roll goes into a game of craps, and the program keeps track of your bankroll and history. It also runs a fairness test on every roll, so if someone swaps in a loaded die (we use one with two 1s and no 5) the stats should start flagging it.

## Objectives

- Read real dice with a camera instead of typing the numbers in. This is the hardware part Dr. Pryor asked for.
- Play pass-line craps with a bankroll, using the rolls from the camera.
- Check whether the dice are fair, and catch a rigged die during the demo.
- Use simulation to show what different betting strategies do to your money over many sessions.

## Requirements

Must have:
- Pass-line craps rules (7 or 11 wins on the come-out roll, 2, 3 or 12 loses, otherwise roll the point again before a 7)
- Bankroll and round history, with errors for bad bets
- Rolls from the webcam, or simulated rolls if there's no camera
- A fairness test on the dice

Should have:
- A screen showing the camera, the game state and the fairness stats
- A simulated rigged die that matches the real one we made
- Unit tests for the game rules

Could have:
- Betting strategy comparison over thousands of sessions (done, see `strategies.py`)

## Approach

Packages: `pygame` for the window, `opencv-python` and `numpy` for reading the dice, `scipy` for the statistics, `pytest` for testing.

How it fits together:

1. `dice_detector.py` finds each die in the camera frame (threshold, then contours), then counts the dark round dots inside it.
2. `main.py` is the Pygame app. It shows the camera and passes each roll to the game.
3. `craps.py` has the game. `CrapsGame` takes one roll at a time, so it works the same with the camera, a button, or a simulation. Bad bets and bad rolls raise our own exceptions (`CrapsError` and its subclasses), and the app shows the message.
4. `fairness.py` runs a chi-square test on how often each face shows up.
5. `strategies.py` plays thousands of simulated sessions with different betting strategies and reports the average result, a 95% confidence interval, and how many sessions went broke.

`casino.py` is the `Game` base class from our lightning talk. `PassLine` in `craps.py` inherits from it, so the lightning talk's `simulate()` and `analyze()` work on craps without changes.

Stuff from class that we used: classes with `__init__` and `__str__`, inheritance with `super()`, our own exception classes with `raise` and `try`/`except`/`else`, lists, tuples and dictionaries, list comprehensions, passing functions as arguments (the betting strategies), `filter` with `lambda`, iterators, and pytest with fixtures and `pytest.raises`.

## Who did what

Everyone had a main area, but we worked through the integration together.

- Sam Moon: camera and OpenCV dice reading, the Pygame app, fairness check, CSV export
- John Shaheen: statistics and the fairness/anomaly side
- Tariq Wrensford: craps rules and bankroll (`craps.py`), betting strategy simulation (`strategies.py`), tests (`test_craps.py`), and hooking the game into the app

## How to run it

You need Python 3.10 or newer.

```bash
pip install -r requirements.txt
python main.py
```

If the webcam doesn't open, change `CAMERA_INDEX` near the top of `main.py` from `0` to `1`. On a Mac you also have to let Terminal use the camera (System Settings > Privacy & Security > Camera). On a Mac you'll see a bunch of "SDLApplication is implemented in both..." warnings when it starts. That comes from OpenCV and Pygame both shipping SDL, and the app still runs.

Camera setup that works best: white dice with black dots, a dark plain background, the camera looking straight down, and steady light. Screen pictures of dice that show printed numbers (like Google's dice roller) won't read correctly, since the detector counts dots.

Controls:

- Start Round: bet and start a round
- -10 / +10: change the bet
- Capture Webcam Roll (or Space): use the two dice the camera sees
- Sim Fair Roll (F) and Sim Biased Roll (B): test without the camera. Biased uses our rigged die.
- Save CSV: saves the roll history to `data/dice_roll_history.csv`
- Reset Game / Reset Stats

To run the strategy simulation by itself:

```bash
python strategies.py
```

To run the tests:

```bash
pytest -q
```

## Results

The exact chance of winning a pass-line bet with fair dice is 244/495 (about 0.493). A 20,000-round simulation agrees with that, and the test for it passes. With our rigged die the chance drops to about 0.451.

Strategy simulation, 2,000 sessions each, starting with $1,000, up to 200 rounds of $10:

| Dice | Strategy | Average end | 95% CI | Went broke |
|---|---|---|---|---|
| Fair | Flat $10 | $970.64 | $964 to $977 | 0% |
| Fair | Double after a loss | $906.71 | $866 to $948 | 48.5% |
| Rigged | Flat $10 | $803.65 | $798 to $810 | 0% |
| Rigged | Double after a loss | $499.88 | $465 to $535 | 69.7% |

Doubling after a loss doesn't beat the house. It just turns slow losses into a coin flip on going broke.

Known issue: the fairness check adds both dice together, so the fair die can hide the rigged one. After 40 simulated rigged rolls it still said "no strong bias". We're working on tracking each die separately.

## Files

- `main.py`: Pygame app
- `dice_detector.py`: OpenCV dice reading
- `craps.py`: craps rules, dice, bankroll
- `casino.py`: `Game` base class from the lightning talk
- `strategies.py`: betting strategy simulation
- `fairness.py`: chi-square fairness check
- `history.py`: CSV export
- `test_craps.py`, `test_core.py`: tests

## Links

- Presentation slides: (add link)
- Project proposal: (add link)
