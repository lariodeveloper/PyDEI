"""Manual test screen for the editor: uv run python -m pydei.editor.demo [file]"""

import json
import os
import sys
from pathlib import Path

import flet as ft

from pydei.editor.client import (
    MONACO_DIR,
    PACKAGE_DIR,
    find_client,
    monaco_installed,
    read_pin,
    workspace_root,
)
from pydei.editor.control import CodeEditor, language_for

SAMPLE = 'def greet(name: str) -> str:\n    return f"Hello, {name}!"\n\n\nprint(greet("PyDEI"))\n'
BUILD_HINT = "Run: uv run python scripts/build_client.py"


def load(path: str | None) -> tuple[str, str]:
    """Return (text, error). The BOM is stripped; errors go on screen, not to a crash."""
    if path is None:
        return SAMPLE, ""
    try:
        return Path(path).read_bytes().decode("utf-8").removeprefix("﻿"), ""
    except (OSError, UnicodeDecodeError) as error:
        return "", f"Could not open {path}: {error}"


def main() -> int:
    client = find_client(workspace_root())
    if client is None:
        print(f"PyDEI editor client not built. {BUILD_HINT}", file=sys.stderr)
        return 1
    if not monaco_installed(MONACO_DIR, read_pin(PACKAGE_DIR / "monaco.json")):
        print(f"Monaco editor files missing. {BUILD_HINT}", file=sys.stderr)
        return 1
    os.environ["FLET_VIEW_PATH"] = str(client)
    file = sys.argv[1] if len(sys.argv) > 1 else None
    text, error = load(file)
    uri = Path(file).resolve().as_uri() if file else "file:///sample.py"
    language = language_for(file or "sample.py")

    def app(page: ft.Page) -> None:
        page.title = "PyDEI editor demo"
        status = ft.Text(error, color=ft.Colors.ERROR if error else None)

        def on_shortcut(e: ft.Event) -> None:
            status.value = f"{json.loads(e.data)['key']} received"
            status.update()

        def on_change(e: ft.Event) -> None:
            status.value = f"dirty: {json.loads(e.data)['dirty']}"
            status.update()

        async def on_ready(e: ft.Event) -> None:
            await editor.open_document(uri, text.replace("\r\n", "\n"), language)

        editor = CodeEditor(
            shortcuts=["ctrl+s"],
            on_shortcut=on_shortcut,
            on_change=on_change,
            on_ready=on_ready,
            expand=True,
        )

        def toggle_theme(_: ft.Event) -> None:
            editor.dark = not editor.dark
            editor.update()

        async def read_back(_: ft.Event) -> None:
            value = await editor.get_text(uri)
            status.value = f"{len(value)} characters, CRLF: {'\r\n' in value}"
            status.update()

        page.add(
            ft.TextField(label="Flet field"),
            ft.Row(
                [
                    ft.Button("Toggle theme", on_click=toggle_theme),
                    ft.Button("Read back", on_click=read_back),
                    status,
                ]
            ),
            editor,
        )

    ft.run(app)
    return 0


if __name__ == "__main__":
    sys.exit(main())
