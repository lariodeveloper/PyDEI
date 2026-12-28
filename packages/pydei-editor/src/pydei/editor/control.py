"""Monaco code editor as a Flet control (Dart side: flutter/pydei_editor)."""

import contextlib
import json
from dataclasses import field
from typing import Any

import flet as ft

from pydei.editor.client import MONACO_DIR, WEB_DIR

_LANGUAGES = {
    ".py": "python",
    ".pyw": "python",
    ".pyi": "python",
    ".toml": "ini",  # Monaco has no TOML
    ".json": "json",
    ".pydeiform": "json",
    ".md": "markdown",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".html": "html",
    ".css": "css",
    ".js": "javascript",
}


def language_for(name: str) -> str:
    """Monaco language id for a file name."""
    dot = name.rfind(".")
    return _LANGUAGES.get(name[dot:].lower(), "plaintext") if dot >= 0 else "plaintext"


@ft.control("PydeiCodeEditor")
class CodeEditor(ft.LayoutControl):
    """One Monaco editor showing one document (model) at a time; documents are keyed by `uri`.

    Event `data` is always a JSON string: `on_change` {"uri", "dirty"} (sent when `dirty` flips),
    `on_edit` {"uri", "changes"} (every content change of any open document, LSP-shaped: 0-based
    `range` in UTF-16 columns plus `text`), `on_shortcut` {"key"}, `on_complete` {"id", "uri",
    "line", "character"} (0-based, UTF-16) and `on_resolve` {"id", "item"} (an LSP completion
    item). Both wait for `answer(id, result)`, and so does `on_definition` {"id", "uri", "line",
    "character"}: a list of {"uri", "range", "text"}, with `text` None when the document is open
    here or can't be read. `on_goto` {"from": {"uri", "line", "column"}, "to": {"uri", "line",
    "column", "length"}} (1-based, as in `reveal`) asks to show a definition the user went to.
    `on_hover` {"id", "expression"}, only while a current line is set, waits for `answer` with the
    text to show for the name under the mouse, or None.
    `on_breakpoint_click` {"uri", "line"} asks to toggle a breakpoint (margin click or
    `toggle_breakpoint`); the marks only change with `set_breakpoints`. `on_breakpoints_moved`
    {"uri", "lines"} tells where edits took them. Both are 1-based.
    Texts cross the bridge with "\n" line endings.
    """

    dark: bool = True
    shortcuts: list[str] = field(default_factory=list)
    aria_label: str = "Code editor"
    web_dir: str = ""
    monaco_dir: str = ""
    on_ready: ft.ControlEventHandler["CodeEditor"] | None = None
    on_change: ft.ControlEventHandler["CodeEditor"] | None = None
    on_edit: ft.ControlEventHandler["CodeEditor"] | None = None
    on_shortcut: ft.ControlEventHandler["CodeEditor"] | None = None
    on_complete: ft.ControlEventHandler["CodeEditor"] | None = None
    on_resolve: ft.ControlEventHandler["CodeEditor"] | None = None
    on_definition: ft.ControlEventHandler["CodeEditor"] | None = None
    on_goto: ft.ControlEventHandler["CodeEditor"] | None = None
    on_hover: ft.ControlEventHandler["CodeEditor"] | None = None
    on_breakpoint_click: ft.ControlEventHandler["CodeEditor"] | None = None
    on_breakpoints_moved: ft.ControlEventHandler["CodeEditor"] | None = None

    def init(self) -> None:
        self.web_dir = self.web_dir or str(WEB_DIR)
        self.monaco_dir = self.monaco_dir or str(MONACO_DIR)

    async def _post(self, message: dict[str, Any]) -> None:
        await self._invoke_method("post", arguments={"json": json.dumps(message)})

    async def _request(self, op: str, **args: Any) -> Any:
        reply = await self._invoke_method(
            "request", arguments={"json": json.dumps({"op": op, **args})}, timeout=30
        )
        return json.loads(reply) if reply else None

    async def open_document(
        self, uri: str, text: str, language: str, read_only: bool = False
    ) -> None:
        """Create the document and show it."""
        message = {"uri": uri, "text": text, "language": language, "read_only": read_only}
        await self._post({"type": "open", **message})

    async def show_document(self, uri: str) -> None:
        await self._post({"type": "show", "uri": uri})

    async def close_document(self, uri: str) -> None:
        await self._post({"type": "close", "uri": uri})

    async def replace_text(self, uri: str, text: str) -> None:
        """Replace the text (reload from disk); it becomes the saved state."""
        await self._post({"type": "replace", "uri": uri, "text": text})

    async def mark_saved(self, uri: str) -> None:
        await self._post({"type": "saved", "uri": uri})

    async def insert_text(self, uri: str, line: int, text: str) -> None:
        """Insert `text` at the start of 1-based `line` (past the last line: at the end) as an
        edit: it can be undone and leaves the document changed."""
        await self._post({"type": "insert", "uri": uri, "line": line, "text": text})

    async def edit_text(self, uri: str, edits: list[dict]) -> None:
        """Replace ranges of the document, all in one undo step. Each edit has the 1-based `line`
        and `column` (in UTF-16 units), the `length` to replace and the new `text`."""
        await self._post({"type": "edits", "uri": uri, "edits": edits})

    async def set_markers(self, uri: str, markers: list[dict]) -> None:
        """Show LSP diagnostics (0-based ranges) as the document's markers; [] removes them."""
        await self._post({"type": "markers", "uri": uri, "markers": markers})

    async def set_breakpoints(self, uri: str, lines: list[int] | None) -> None:
        """Mark these 1-based lines in the margin; None hides the margin of this document."""
        await self._post({"type": "breakpoints", "uri": uri, "lines": lines})

    async def toggle_breakpoint(self) -> None:
        """The same as a margin click on the cursor's line."""
        await self._post({"type": "toggle_breakpoint"})

    async def set_current_line(
        self, uri: str | None, line: int = 0, message: str | None = None
    ) -> None:
        """Highlight the 1-based line where the app is paused; None removes it. It follows the
        edits, and waits for the document when that isn't open. `message` goes under the line."""
        await self._post({"type": "current_line", "uri": uri, "line": line, "message": message})

    async def announce(self, text: str) -> None:
        """Have the screen reader say this."""
        await self._post({"type": "announce", "text": text})

    async def answer(self, id: int, result: Any) -> None:
        """Answer the page's `complete`, `resolve`, `definition` or `hover` request `id`."""
        await self._post({"type": "answer", "id": id, "result": result})

    async def reveal(self, uri: str, line: int, column: int, length: int) -> None:
        """Show the document and select `length` UTF-16 units from line/column (1-based)."""
        message = {"uri": uri, "line": line, "column": column, "length": length}
        await self._post({"type": "reveal", **message})

    async def run_action(self, action_id: str) -> None:
        """Run a Monaco action (e.g. `actions.find`) on the active document."""
        await self._post({"type": "action", "id": action_id})

    async def rename_document(self, old_uri: str, new_uri: str, language: str) -> None:
        """Key the document by `new_uri`, keeping its text, undo history and view state."""
        message = {"old_uri": old_uri, "new_uri": new_uri, "language": language}
        await self._post({"type": "rename", **message})

    async def get_text(self, uri: str) -> str:
        return await self._request("get_text", uri=uri)

    async def get_position(self) -> dict | None:
        """Where the cursor is: {"uri", "line", "column"} from 1; None with no document."""
        return await self._request("position")

    async def focus(self) -> None:
        """Take the keyboard to the text; before the page is ready, nothing happens."""
        with contextlib.suppress(RuntimeError):
            await self._invoke_method("focus")
