"""The libraries PyDEI suggests, and the files of a project that has them (no Flet)."""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from functools import cache
from pathlib import Path

# Copied as they are, but for the {{marks}}. The .tmpl keeps our tools from reading them as code.
_FOLDER = Path(__file__).parent / "templates" / "standard"
_IF = re.compile(r"^\{\{if (\w+)\}\}\n(.*?)^\{\{end\}\}\n", re.MULTILINE | re.DOTALL)


@dataclass(frozen=True)
class Library:
    """One choice: packages that are used together."""

    packages: dict[str, tuple[str, str]]  # name: (oldest version, what it is for)
    needs: tuple[str, ...] = ()  # other choices its files use
    dev: bool = False  # only to develop: it does not go into the app


LIBRARIES = {
    "database": Library(
        {
            "sqlalchemy": ("2.1", "Read and write the database"),
            "alembic": ("1.20", "Change the tables without losing what is in them"),
        },
        needs=("folders",),
    ),
    "passwords": Library(
        {
            "cryptography": (
                "51.0",
                "Save passwords (`services/passwords.py`) and encrypt data",
            )
        }
    ),
    "secrets": Library(
        {"keyring": ("25.7", "Keep the keys of other systems in Windows, not in your code")}
    ),
    "web": Library({"httpx": ("0.29", "Call web APIs")}),
    "folders": Library({"platformdirs": ("4.16", "Find the folder where the app can save files")}),
    "spreadsheets": Library({"openpyxl": ("3.1", "Read and write Excel spreadsheets")}),
    "pdf": Library({"reportlab": ("5.2", "Make PDF files")}),
    "images": Library({"pillow": ("13.0", "Resize, crop and convert images")}),
    # It asks for the version of Flet it goes with, so uv finds the right one.
    "charts": Library({"flet-charts": ("1.1.4", "Draw the Chart component")}),
    "tests": Library({"pytest": ("9.2", "Run the tests. It does not go into the app")}, dev=True),
}

# The ones a new project can start with. Not everyone needs charts.
STANDARD = tuple(key for key in LIBRARIES if key != "charts")

# The files that only make sense with a library. A file under two of these needs both.
_ONLY_WITH = (
    ("src/db/", "database"),
    ("src/services/passwords.py", "passwords"),
    ("tests/", "tests"),
    ("tests/test_db.py", "database"),
    ("tests/test_passwords.py", "passwords"),
)


def with_needed(chosen: Iterable[str]) -> set[str]:
    """`chosen` and what those libraries need."""
    chosen = set(chosen)
    return chosen.union(*(LIBRARIES[key].needs for key in chosen))


@cache
def _templates() -> dict[str, str]:
    return {
        file.relative_to(_FOLDER).with_suffix("").as_posix(): file.read_text(encoding="utf-8")
        for file in _FOLDER.rglob("*.tmpl")
    }


def project_files(name: str, chosen: Iterable[str]) -> dict[str, str]:
    """The text of each file of a new project with these libraries, but not its form."""
    chosen = with_needed(chosen)
    packages = [
        (package, version, use, library.dev)
        for key, library in LIBRARIES.items()
        if key in chosen
        for package, (version, use) in library.packages.items()
    ]
    marks = {
        "name": name,
        "dependencies": "".join(f'    "{p}>={v}",\n' for p, v, _, dev in packages if not dev),
        "dev": "".join(f'    "{p}>={v}",\n' for p, v, _, dev in packages if dev),
        "libraries": "".join(f"| `{p}` | {use} |\n" for p, _, use, _ in packages),
    }

    def fill(text: str) -> str:
        text = _IF.sub(lambda m: m[2] if m[1] in chosen or marks.get(m[1]) else "", text)
        text = re.sub(r"\{\{(\w+)\}\}\n", lambda m: marks[m[1]].rstrip("\n") + "\n", text)
        return re.sub(r"\{\{(\w+)\}\}", lambda m: marks[m[1]], text)

    return {
        path: fill(text)
        for path, text in _templates().items()
        if all(key in chosen for start, key in _ONLY_WITH if path.startswith(start))
    }
