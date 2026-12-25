"""The notes, kept in a text file with one note per line."""

from pathlib import Path

FILE = Path(__file__).parents[2] / "notes.txt"


def load_notes() -> list[str]:
    return FILE.read_text(encoding="utf-8").splitlines() if FILE.exists() else []


def add_note(note: str) -> None:
    with FILE.open("a", encoding="utf-8") as file:
        file.write(note + "\n")


def clear_notes() -> None:
    FILE.unlink(missing_ok=True)
