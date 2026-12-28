"""The Database menu with a scripted Alembic (spec 2026-12-27-database-menu)."""

import asyncio
import sys
from types import SimpleNamespace

import pytest

from pydei.designer import create_project
from pydei.studio import database
from pydei.studio.database import DatabaseMenu, run_alembic
from pydei.studio.environment import find_runtime_dir
from pydei.studio.state import StudioState
from pydei.studio.strings import TEXT

NEW = (255, "FAILED: New upgrade operations detected: [('add_table', ...)]\n")
OK = (0, "")


@pytest.fixture
def menu(tmp_path, monkeypatch):
    """A menu whose Alembic answers what `menu.answers` says. `menu.log` has all that happened."""
    root = create_project(tmp_path / "app", "app", find_runtime_dir(), libraries=["database"]).root
    log: list = []

    async def begin():
        log.append("begin")
        return True

    async def opened(path, edit):
        log.append(("open", path.name))

    async def deleted(paths):
        log.append(("closed", [p.name for p in paths]))

    bottom = SimpleNamespace(
        write=lambda kind, text="": log.append((kind, text)), show_tab=lambda tab: None
    )
    state = StudioState(SimpleNamespace(root=root))
    state.delete_path = lambda path: (path.unlink(), [path])[1]
    studio = SimpleNamespace(state=state, bottom=bottom)
    menu = DatabaseMenu(None, studio, begin, lambda: log.append("end"), opened, deleted)
    menu.log, menu.answers, menu.root = log, {}, root
    menu.say, menu.agree, menu.asked = "create bill", True, []

    async def run(*args):
        answer = menu.answers.get(args[0], OK)
        log.append(args[0])
        return answer(*args) if callable(answer) else answer

    async def ask_text(page, title, label, value="", ok=""):
        return menu.say

    async def ask(page, title, message, yes, no):
        menu.asked.append(message)
        return menu.agree

    menu._run = run
    monkeypatch.setattr(database, "ask_text", ask_text)
    monkeypatch.setattr(database, "ask", ask)
    monkeypatch.setattr(database, "show_message", lambda page, text: log.append(("say", text)))
    return menu


def _versions(menu):
    folder = menu.root / "src" / "db" / "migrations" / "versions"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def test_create_migration_updates_first_and_opens_the_file(menu):
    folder = _versions(menu)
    (folder / "1_old.py").touch()

    def revision(*args):
        assert args == ("revision", "--autogenerate", "--message=create bill")
        (folder / "2_create_bill.py").touch()
        return OK

    menu.answers = {"check": NEW, "revision": revision}
    asyncio.run(menu.create_migration())
    assert [x for x in menu.log if isinstance(x, str)] == [
        *("begin", "upgrade", "check", "revision", "end")
    ]
    done = TEXT["migration_created"]
    assert menu.log[-3:] == [("open", "2_create_bill.py"), ("ok", done), ("say", done)]


def test_create_migration_without_changes(menu):
    asyncio.run(menu.create_migration())
    assert "revision" not in menu.log
    assert menu.log[-2:] == [("say", TEXT["no_model_changes"]), "end"]


@pytest.mark.parametrize("step", ["upgrade", "check", "revision"])
def test_an_error_goes_to_the_console(menu, step):
    menu.answers = {"check": NEW} | {step: (1, "Traceback\nNameError: x\n")}
    asyncio.run(menu.create_migration())
    assert ("err", "NameError: x") in menu.log and menu.log[-1] == "end"
    assert ("say", TEXT["database_failed"]) in menu.log


def test_no_description_does_nothing(menu):
    menu.say = None
    asyncio.run(menu.create_migration())
    assert menu.log == []


HEADS = "Rev: 2 (head)\nParent: 1\nPath: {path}\n\n    create bill\n"


@pytest.mark.parametrize("applied", [True, False])
def test_undo_the_last_migration(menu, applied):
    path = _versions(menu) / "2_create_bill.py"
    path.touch()
    menu.answers = {
        "heads": (0, HEADS.format(path=path)),
        "current": (0, "2 (head)\n" if applied else "1\n"),
    }
    asyncio.run(menu.undo_migration())
    assert not path.exists() and ("closed", [path.name]) in menu.log
    assert ("downgrade" in menu.log) is applied
    assert ("all their data" in menu.asked[0]) is applied


def test_undo_can_be_refused_and_can_fail(menu):
    path = _versions(menu) / "2_create_bill.py"
    path.touch()
    menu.answers = {
        "heads": (0, HEADS.format(path=path)),
        "current": (0, "2 (head)\n"),
        "downgrade": (1, "no such table\n"),
    }
    menu.agree = False
    asyncio.run(menu.undo_migration())
    assert "downgrade" not in menu.log and menu.log[-1] == "end"
    menu.agree = True
    asyncio.run(menu.undo_migration())
    assert ("err", "no such table") in menu.log and path.exists()


@pytest.mark.parametrize("heads", ["", (HEADS + HEADS).format(path="a.py")])
def test_undo_without_one_last_migration(menu, heads):
    menu.answers = {"heads": (0, heads)}
    asyncio.run(menu.undo_migration())
    text = "several_migrations" if heads else "no_migrations"
    assert ("say", TEXT[text]) in menu.log and "current" not in menu.log


def test_update_and_history(menu):
    asyncio.run(menu.update())
    assert ("say", TEXT["database_updated"]) in menu.log
    assert ("ok", TEXT["database_updated"]) in menu.log
    menu.answers = {"history": (0, "1 -> 2 (head) (current), create bill\n")}
    asyncio.run(menu.history())
    assert ("info", "1 -> 2 (head) (current), create bill") in menu.log
    menu.answers = {}
    asyncio.run(menu.history())
    assert ("say", TEXT["no_migrations"]) in menu.log


def test_new_model_opens_and_a_bad_name_is_told(menu):
    menu.say = "bill"
    asyncio.run(menu.new_model())
    assert menu.log == [("open", "bill.py")]
    asyncio.run(menu.new_model())
    assert menu.log[-1] == ("say", "bill.py already exists")
    menu.say = "Bill"
    asyncio.run(menu.new_model())
    assert "snake_case" in menu.log[-1][1]


def test_what_is_on(menu):
    menu.refresh(enabled=False)
    assert menu.control.visible
    assert [item.disabled for item in menu.control.controls] == [False, True, True, True, True]
    (menu.root / "src" / "db" / "migrations" / "env.py").unlink()
    menu.refresh(enabled=True)
    assert not menu.control.visible


def test_run_alembic_gives_the_code_and_all_the_output(tmp_path):
    (tmp_path / "alembic.py").write_text(
        "import sys\nprint('olá', sys.argv[1:], flush=True)\nsys.exit('bad')\n", "utf-8"
    )
    started: list = []
    code, text = run_alembic(tmp_path, sys.executable, ["check"], started.append)
    assert (code, text.splitlines()) == (1, ["olá ['check']", "bad"]) and len(started) == 1
    code, text = run_alembic(tmp_path, tmp_path / "none.exe", [], started.append)
    assert code != 0 and text
