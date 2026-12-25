"""The math of the bill, and the file where the results are saved."""

import argparse
import os
from pathlib import Path

FILE = Path(__file__).parents[2] / "bills.txt"
CURRENCY = os.environ.get("CURRENCY", "$")

parser = argparse.ArgumentParser()
parser.add_argument("--tip", type=float, default=0, help="tip, in percent")
TIP = parser.parse_args().tip


def share(total: float, people: int) -> str:
    with_tip = total * (1 + TIP / 100)
    each = with_tip / people
    return f"{CURRENCY}{each:.2f} each"


def save(text: str) -> None:
    with FILE.open("a", encoding="utf-8") as file:
        file.write(text + "\n")
