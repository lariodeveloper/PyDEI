"""The files of a standard or custom project (spec 2026-12-27-custom-project)."""

import ast
import sys
import tomllib
from itertools import combinations

from pydei.designer.libraries import LIBRARIES, STANDARD, project_files, with_needed

PACKAGES = {name for library in LIBRARIES.values() for name in library.packages}
OURS = {"pydei", "db", "forms", "services"}


def _imported(code: str) -> set[str]:
    names = set()
    for node in ast.walk(ast.parse(code)):
        if isinstance(node, ast.Import):
            names |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and not node.level:
            names.add(node.module.split(".")[0])
    return names - OURS - set(sys.stdlib_module_names)


def test_every_choice_gives_a_project_with_only_what_was_chosen():
    keys = STANDARD
    for size in range(len(keys) + 1):
        for chosen in combinations(keys, size):
            packages = {name for key in with_needed(chosen) for name in LIBRARIES[key].packages}
            files = project_files("my-app", chosen)
            assert not [path for path, text in files.items() if "{{" in text], chosen
            config = tomllib.loads(files["pyproject.toml"])
            groups = config.get("dependency-groups", {}).get("dev", [])
            listed = config["project"]["dependencies"] + groups
            assert {item.split(">=")[0] for item in listed} == packages | {"pydei-runtime"}
            assert not [p for p in PACKAGES - packages if p in files["README.md"]], chosen
            for path, text in files.items():
                if path.endswith(".py"):
                    assert _imported(text) <= packages, (chosen, path)
                    if "from db." in text:
                        assert "src/db/connection.py" in files, (chosen, path)


def test_a_new_project_has_no_charts():
    assert set(LIBRARIES) - set(STANDARD) == {"charts"}


def test_nothing_chosen_still_has_the_folders():
    files = project_files("my-app", [])
    folders = {path.split("/")[1] for path in files if path.startswith("src/")}
    assert folders == {"assets", "components", "main.py", "reports", "services"}
    assert not any(path.startswith("tests/") for path in files)
    assert files["src/main.py"].splitlines() == [
        "from pydei.runtime import run",
        "",
        "from forms.main_window import MainWindow",
        "",
        'if __name__ == "__main__":',
        "    run(MainWindow)",
    ]


def test_text_of_the_files_has_no_leftover_blank_lines():
    # but for the database, whose README has code with them
    for chosen in ([], ["web"], ["tests"], set(STANDARD) - {"database"}):
        files = project_files("my-app", chosen)
        for path in ("README.md", "pyproject.toml"):
            assert "\n\n\n" not in files[path] and files[path].endswith("\n")
            assert not files[path].endswith("\n\n"), (chosen, path)
