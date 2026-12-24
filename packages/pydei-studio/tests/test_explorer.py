"""Explorer flows with a fake page and dialogs (spec 2026-12-24-quick-fixes)."""

import asyncio
from types import SimpleNamespace

import pytest

from pydei.designer import create_project
from pydei.studio import explorer
from pydei.studio.editor_area import EditorArea
from pydei.studio.environment import find_runtime_dir
from pydei.studio.explorer import Explorer
from pydei.studio.state import StudioState


@pytest.mark.parametrize("target", ["src/models/a.py", "src/models"])
@pytest.mark.parametrize("dirty", [True, False])
def test_delete_warns_about_unsaved_tabs(tmp_path, monkeypatch, target, dirty):
    asked: list = []

    async def ask(page, title, message):
        asked.append(message)
        return False

    monkeypatch.setattr(explorer, "ask", ask)
    project = create_project(tmp_path / "app", "app", find_runtime_dir())
    root = project.root
    (root / "src" / "models" / "a.py").write_text("x = 1\n", encoding="utf-8")
    page = SimpleNamespace(theme_mode=None, platform_brightness=None, update=lambda: None)
    editor = EditorArea(page)
    editor.tabs.open(root / "src" / "models" / "a.py", preview=False)
    editor.tabs.open(root / "src" / "main.py", preview=False)
    editor.tabs.set_dirty(root / "src" / "main.py", True)  # not deleted: never mentioned
    editor.tabs.set_dirty(root / "src" / "models" / "a.py", dirty)
    studio = SimpleNamespace(state=StudioState(project), editor=editor)
    asyncio.run(Explorer(studio, page, None, None, None).delete(root / target))
    [message] = asked
    assert ("unsaved changes" in message) is dirty
    assert "main.py" not in message
