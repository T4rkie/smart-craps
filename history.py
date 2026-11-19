import csv
from datetime import datetime
from pathlib import Path


def save_history(path, analyzer):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    export_time = datetime.now().isoformat(timespec="seconds")

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(
            ["roll_number", "die_1", "die_2", "source", "exported_at"]
        )

        for number, (die1, die2, source) in enumerate(
            analyzer.roll_pairs, start=1
        ):
            writer.writerow([number, die1, die2, source, export_time])

    return path
