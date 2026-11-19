import random
import sys
from pathlib import Path

import cv2
import pygame

from casino import InsufficientFundsError
from craps import RIGGED_FACES, CrapsError, CrapsGame
from dice_detector import DiceDetector
from fairness import FairnessAnalyzer
from history import save_history


WIDTH, HEIGHT = 1280, 860
CAMERA_W, CAMERA_H = 760, 570
CAMERA_INDEX = 0

BG = (22, 27, 34)
PANEL = (32, 39, 49)
TEXT = (240, 244, 248)
MUTED = (160, 170, 182)
ACCENT = (65, 130, 230)
GOOD = (50, 180, 110)
WARN = (235, 90, 80)
GOLD = (235, 190, 65)
BAR = (105, 145, 220)


class Button:
    def __init__(self, rect, text, color=ACCENT):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.color = color

    def draw(self, screen, font):
        pygame.draw.rect(screen, self.color, self.rect, border_radius=8)
        label = font.render(self.text, True, TEXT)
        screen.blit(
            label,
            (
                self.rect.centerx - label.get_width() // 2,
                self.rect.centery - label.get_height() // 2,
            ),
        )

    def clicked(self, pos):
        return self.rect.collidepoint(pos)


class SmartCrapsApp:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Smart Craps")
        self.clock = pygame.time.Clock()

        self.font = pygame.font.SysFont("arial", 22)
        self.small = pygame.font.SysFont("arial", 17)
        self.big = pygame.font.SysFont("arial", 34, bold=True)

        self.game = CrapsGame(1000)
        self.analyzer = FairnessAnalyzer(60, 0.01)
        self.detector = DiceDetector()

        self.bet = 50
        self.last_roll = None
        self.last_source = "-"
        self.status = "Start a round, then capture or simulate a roll."
        self.current_frame = None
        self.annotated_frame = None
        self.preview_values = []
        self.camera_ok = False

        self.cap = cv2.VideoCapture(CAMERA_INDEX)
        if self.cap.isOpened():
            self.camera_ok = True
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        else:
            self.cap.release()
            self.cap = None

        self.buttons = {
            "start": Button((800, 145, 200, 44), "Start Round"),
            "bet_minus": Button((1020, 145, 55, 44), "-10", PANEL),
            "bet_plus": Button((1085, 145, 55, 44), "+10", PANEL),
            "capture": Button(
                (800, 210, 340, 50), "Capture Webcam Roll", GOOD
            ),
            "fair": Button((800, 275, 165, 44), "Sim Fair Roll"),
            "biased": Button(
                (975, 275, 165, 44), "Sim Biased Roll", WARN
            ),
            "save": Button((800, 800, 105, 40), "Save CSV", PANEL),
            "reset_game": Button(
                (915, 800, 105, 40), "Reset Game", PANEL
            ),
            "reset_stats": Button(
                (1030, 800, 110, 40), "Reset Stats", PANEL
            ),
        }

    def capture_camera(self):
        if not self.camera_ok or self.cap is None:
            return

        ok, frame = self.cap.read()
        if not ok:
            self.camera_ok = False
            return

        self.current_frame = frame
        values, annotated, _ = self.detector.detect(frame)
        self.preview_values = values
        self.annotated_frame = annotated

    def camera_surface(self):
        if self.annotated_frame is None:
            return None

        frame = cv2.resize(self.annotated_frame, (CAMERA_W, CAMERA_H))
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame = frame.swapaxes(0, 1)  # pygame wants (x, y); rot90 mirrored the image
        return pygame.surfarray.make_surface(frame)

    def record_roll(self, die1, die2, source):
        self.last_roll = (die1, die2)
        self.last_source = source
        self.analyzer.record(die1, die2, source)

        if self.game.in_round():
            result = self.game.process_roll(die1, die2)
            self.status = result["message"]
        else:
            self.status = (
                f"Recorded {die1} + {die2} for fairness stats. "
                "Start a round to use it in-game."
            )

    def capture_webcam_roll(self):
        if not self.camera_ok or self.current_frame is None:
            self.status = "Webcam unavailable. Use simulation mode."
            return

        values, annotated, _ = self.detector.detect(self.current_frame)
        self.annotated_frame = annotated

        if len(values) != 2:
            self.status = (
                f"Need exactly 2 readable dice; detected {len(values)}. "
                "Adjust the dice or lighting and try again."
            )
            return

        self.record_roll(values[0], values[1], "webcam")

    def simulate_fair(self):
        self.record_roll(
            random.randint(1, 6), random.randint(1, 6), "sim_fair"
        )

    def biased_die(self):
        return random.choice(RIGGED_FACES)  # same as our demo die: two 1s, no 5

    def simulate_biased(self):
        self.record_roll(
            self.biased_die(), random.randint(1, 6), "sim_biased"
        )

    def start_round(self):
        try:
            self.game.start_round(self.bet)
        except (CrapsError, InsufficientFundsError) as e:
            self.status = str(e)
        else:
            self.status = f"Come-out roll. Bet: ${self.bet}"

    def reset_game(self):
        self.game = CrapsGame(1000)
        self.last_roll = None
        self.last_source = "-"
        self.status = "Game reset."

    def handle_click(self, pos):
        if self.buttons["start"].clicked(pos):
            self.start_round()
        elif self.buttons["bet_minus"].clicked(pos):
            self.bet = max(10, self.bet - 10)
        elif self.buttons["bet_plus"].clicked(pos):
            self.bet += 10
        elif self.buttons["capture"].clicked(pos):
            self.capture_webcam_roll()
        elif self.buttons["fair"].clicked(pos):
            self.simulate_fair()
        elif self.buttons["biased"].clicked(pos):
            self.simulate_biased()
        elif self.buttons["save"].clicked(pos):
            path = save_history(
                Path("data") / "dice_roll_history.csv", self.analyzer
            )
            self.status = f"Saved roll history to {path}"
        elif self.buttons["reset_game"].clicked(pos):
            self.reset_game()
        elif self.buttons["reset_stats"].clicked(pos):
            self.analyzer.reset()
            self.status = "Fairness statistics reset."

    def text(self, text, x, y, color=TEXT, font=None):
        label = (font or self.small).render(str(text), True, color)
        self.screen.blit(label, (x, y))

    def wrapped_text(self, text, x, y, width_chars=48, max_lines=3):
        words = text.split()
        lines = []
        line = ""

        for word in words:
            candidate = (line + " " + word).strip()
            if len(candidate) > width_chars:
                if line:
                    lines.append(line)
                line = word
            else:
                line = candidate

        if line:
            lines.append(line)

        for index, line in enumerate(lines[:max_lines]):
            self.text(line, x, y + index * 22, MUTED)

    def draw_camera(self):
        pygame.draw.rect(
            self.screen,
            PANEL,
            (20, 80, CAMERA_W, CAMERA_H),
            border_radius=10,
        )

        surface = self.camera_surface()
        if surface is not None:
            self.screen.blit(surface, (20, 80))
        else:
            self.text(
                "No webcam preview - simulation mode is available.",
                80,
                330,
                MUTED,
                self.font,
            )

        camera_text = (
            "Webcam: connected" if self.camera_ok else "Webcam: unavailable"
        )
        self.text(
            camera_text,
            35,
            675,
            GOOD if self.camera_ok else WARN,
        )
        self.text(
            "Best setup: white dice + dark mat + steady overhead lighting.",
            35,
            705,
            MUTED,
        )

    def draw_game(self):
        self.text("Smart Craps", 800, 25, TEXT, self.big)
        self.text(
            "OpenCV dice reading + Craps + bias detection", 800, 68, MUTED
        )
        self.text(
            f"Bankroll: ${self.game.bankroll}", 800, 108, GOLD, self.font
        )
        self.text(f"Bet: ${self.bet}", 1020, 108)

        for button in self.buttons.values():
            button.draw(self.screen, self.small)

        detected = "-"
        if len(self.preview_values) == 2:
            detected = f"{self.preview_values[0]} + {self.preview_values[1]}"
        elif self.preview_values:
            detected = ", ".join(str(v) for v in self.preview_values)
        self.text(f"Detected now: {detected}", 800, 330, MUTED)

        y = 370
        self.text("Game state", 800, y, TEXT, self.font)
        if not self.game.in_round():
            phase = "waiting"
        elif self.game.point is None:
            phase = "come-out"
        else:
            phase = "point"
        self.text(f"Phase: {phase}", 800, y + 38)
        point = "-" if self.game.point is None else self.game.point
        self.text(f"Point: {point}", 800, y + 65)
        self.text(f"W/L: {self.game.wins()}/{self.game.losses()}", 800, y + 92)

        if self.last_roll:
            self.text(
                f"Last roll: {self.last_roll[0]} + {self.last_roll[1]} "
                f"= {sum(self.last_roll)}",
                800,
                y + 125,
                TEXT,
                self.font,
            )
            self.text(f"Source: {self.last_source}", 800, y + 155, MUTED)

        self.text("Status", 800, 560, TEXT, self.font)
        pygame.draw.rect(
            self.screen, PANEL, (800, 595, 340, 78), border_radius=8
        )
        self.wrapped_text(self.status, 815, 610)

    def draw_fairness(self):
        result = self.analyzer.analyze()
        x = 800
        y = 680

        self.text("Dice fairness", x, y, TEXT, self.font)
        self.text(
            f"Observations: {result.total_observations}",
            x + 200,
            y + 3,
            MUTED,
        )

        max_count = max(max(result.counts), 1)
        base_y = 755
        bar_width = 36
        gap = 14

        for index, count in enumerate(result.counts):
            height = int((count / max_count) * 30)
            bar_x = x + index * (bar_width + gap)
            pygame.draw.rect(
                self.screen,
                BAR,
                (bar_x, base_y - height, bar_width, height),
                border_radius=4,
            )
            self.text(str(index + 1), bar_x + 12, base_y + 2, MUTED)
            self.text(str(count), bar_x + 8, base_y - height - 19, TEXT)

        if result.p_value is None:
            label = result.status
            color = MUTED
        else:
            label = (
                f"p={result.p_value:.4g} | "
                + ("POSSIBLE BIAS" if result.suspicious else "no strong bias")
            )
            color = WARN if result.suspicious else GOOD

        self.text(label, x, 778, color)

    def run(self):
        running = True

        while running:
            self.capture_camera()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    self.handle_click(event.pos)
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        self.capture_webcam_roll()
                    elif event.key == pygame.K_f:
                        self.simulate_fair()
                    elif event.key == pygame.K_b:
                        self.simulate_biased()

            self.screen.fill(BG)
            self.draw_camera()
            self.draw_game()
            self.draw_fairness()
            pygame.display.flip()
            self.clock.tick(30)

        if self.cap is not None:
            self.cap.release()
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    SmartCrapsApp().run()
