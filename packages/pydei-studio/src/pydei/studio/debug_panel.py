"""The Debug tab: call stack and variables of a paused app (spec 2026-12-25-debug-variables)."""

import ast
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path

import flet as ft

from .strings import TEXT
from .theme import CODE_FONT

_HIDDEN_TYPES = {"method", "builtin_function_or_method", "function", "module", "type"}
_CUT = 200  # characters of a value in its row
_LONG = 80  # from here on a button shows the whole value
_HOVER_CUT = 1000
# What debugpy adds to the names of the stack when it stops at an error.
_CURRENT = " (Current frame)"
_CAUSE = re.compile(r"\[Chained Exc: .*\] (.+)", re.DOTALL)
_PLAIN_REPR = re.compile(r"<(?:.*\.)?(\w+) object at 0x[0-9A-Fa-f]+>")  # an object without its own


@dataclass
class _Item:
    """A scope or a variable; `path` names it from the scope down, on every stop."""

    name: str
    value: str
    type: str
    ref: int  # asks for its children; 0: it has none
    path: tuple[str, ...]
    children: list["_Item"] | None = field(default=None)  # None: not loaded


def _frame_name(name: str) -> str:
    cause = _CAUSE.fullmatch(name)
    return TEXT["cause"].format(name=cause[1]) if cause else name.removesuffix(_CURRENT)


def _short(value: str) -> str:
    """The value in one line."""
    plain = _PLAIN_REPR.fullmatch(value)
    return plain[1] if plain else " ".join(value[:_CUT].splitlines())


def _whole(item: _Item) -> str:
    """The value to read or copy: for a text, the text itself instead of its repr."""
    if item.type == "str":
        try:
            return str(ast.literal_eval(item.value))
        except (ValueError, SyntaxError):  # cut by the debugger
            pass
    return item.value


class DebugPanel:
    """`ask(command, **arguments)` gives the debugger's answer, or None when it refuses;
    `on_frame(path, line)` shows a level of the stack; `on_text(name, text)` a whole value."""

    def __init__(
        self,
        ask: Callable[..., Awaitable[dict | None]],
        on_frame: Callable[[Path, int], Awaitable[None]],
        on_text: Callable[[str, str], None],
    ) -> None:
        self._ask = ask
        self._on_frame = on_frame
        self._on_text = on_text
        self._frames: list[dict] = []
        self._selected = 0
        self._frame_id: int | None = None
        self._scopes: list[_Item] = []
        self._open: set[tuple[str, ...]] = {("Locals",)}  # kept from one stop to the next
        self._turn = 0  # what is loading belongs to an older stop or level when this moved on
        self.stack = ft.ListView(spacing=0, expand=True)
        self.variables = ft.ListView(spacing=0, expand=True)
        self.errors = ft.Checkbox(
            label=TEXT["stop_on_errors"],
            value=True,
            tooltip=TEXT["stop_on_errors_tip"],
            label_style=ft.TextStyle(size=12),
            visual_density=ft.VisualDensity.COMPACT,
        )
        self.control = ft.Row(
            [
                ft.Column(
                    [self._title("call_stack"), self.stack, self.errors], spacing=0, expand=1
                ),
                ft.VerticalDivider(width=1),
                ft.Column([self._title("variables"), self.variables], spacing=0, expand=3),
            ],
            spacing=0,
            expand=True,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        self._draw()

    def _title(self, name: str) -> ft.Control:
        text = ft.Text(TEXT[name], size=11, color=ft.Colors.ON_SURFACE_VARIANT)
        return ft.Container(text, padding=ft.Padding.only(left=8, top=4, bottom=2))

    # Loading

    async def show(self, thread_id: int) -> None:
        """Load the stack and the variables of its top level."""
        self._turn += 1
        turn = self._turn
        trace = await self._ask("stackTrace", threadId=thread_id)
        if turn == self._turn and trace is not None:
            self._frames = trace["stackFrames"]
            await self._select(0)

    def clear(self) -> None:
        self._turn += 1
        self._frames, self._scopes, self._frame_id = [], [], None
        self._draw()

    async def _select(self, index: int) -> None:
        if not self._frames:
            self.clear()
            return
        self._turn += 1
        turn = self._turn
        frame_id = self._frames[index]["id"]
        answer = await self._ask("scopes", frameId=frame_id)
        scopes = [
            _Item(s["name"], "", "", s["variablesReference"], (s["name"],))
            for s in (answer or {}).get("scopes", [])
        ]
        for scope in scopes:
            await self._load(scope)
        if turn == self._turn:
            self._selected, self._frame_id, self._scopes = index, frame_id, scopes
            self._draw()

    async def _load(self, item: _Item) -> None:
        """Load the children of an open item, and of the open ones among them."""
        if not item.ref or item.path not in self._open:
            return
        if item.children is None:
            answer = await self._ask("variables", variablesReference=item.ref)
            if answer is None:
                return
            item.children = [
                _Item(
                    v["name"],
                    v["value"],
                    v.get("type") or "",
                    v["variablesReference"],
                    (*item.path, v["name"]),
                )
                for v in answer["variables"]
                if v.get("type") not in _HIDDEN_TYPES and v["name"] != "len()"
            ]
        for child in item.children:
            await self._load(child)

    async def _toggle(self, item: _Item) -> None:
        if self._is_open(item):
            self._open.discard(item.path)
        else:
            turn = self._turn
            self._open.add(item.path)
            await self._load(item)
            if turn != self._turn:
                return
        self._draw()

    async def evaluate(self, expression: str) -> str | None:
        """What to show for the name under the mouse; None when there is nothing to say."""
        if self._frame_id is None:
            return None
        answer = await self._ask(
            "evaluate", expression=expression, frameId=self._frame_id, context="hover"
        )
        if answer is None or answer.get("type") in _HIDDEN_TYPES:
            return None
        return f"{expression}: {answer.get('type')} = {answer['result']}"[:_HOVER_CUT]

    # Drawing

    def _is_open(self, item: _Item) -> bool:
        return item.path in self._open and item.children is not None

    def _draw(self) -> None:
        self.stack.controls = [self._frame_row(i, f) for i, f in enumerate(self._frames)]
        rows: list[ft.Control] = []
        for scope in self._scopes:
            self._add_rows(rows, scope)
        if not rows:
            text = ft.Text(TEXT["not_paused"], size=12, color=ft.Colors.ON_SURFACE_VARIANT)
            rows = [ft.Container(text, padding=8)]
        self.variables.controls = rows
        try:
            self.control.update()
        except RuntimeError:  # not on a page, or its tab was never shown
            pass

    def _frame_row(self, index: int, frame: dict) -> ft.Control:
        path = Path(frame.get("source", {}).get("path") or "?")

        async def go(e: ft.Event | None) -> None:
            await self._select(index)
            await self._on_frame(path, frame["line"])

        return ft.Container(
            ft.Row(
                [
                    ft.Text(
                        _frame_name(frame["name"]), size=12, font_family=CODE_FONT, no_wrap=True
                    ),
                    ft.Text(
                        f"{path.name}:{frame['line']}",
                        size=12,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                        no_wrap=True,
                    ),
                ],
                spacing=8,
            ),
            padding=ft.Padding.symmetric(horizontal=8, vertical=2),
            bgcolor=ft.Colors.PRIMARY_CONTAINER if index == self._selected else None,
            on_click=go,
        )

    def _add_rows(self, rows: list[ft.Control], item: _Item) -> None:
        rows.append(self._item_row(item))
        if self._is_open(item):
            for child in item.children:
                self._add_rows(rows, child)

    def _item_row(self, item: _Item) -> ft.Control:
        arrow = ft.Icons.EXPAND_MORE if self._is_open(item) else ft.Icons.CHEVRON_RIGHT
        muted = ft.Colors.ON_SURFACE_VARIANT
        parts: list[ft.Control] = [
            ft.Icon(arrow, size=16, color=muted) if item.ref else ft.Container(width=16),
            ft.Text(item.name, size=12, font_family=CODE_FONT, no_wrap=True),
        ]
        if len(item.path) > 1:
            parts.append(
                ft.Text(
                    _short(item.value),
                    size=12,
                    font_family=CODE_FONT,
                    color=ft.Colors.PRIMARY,
                    no_wrap=True,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    expand=True,
                )
            )
            if len(_short(item.value)) > _LONG:
                parts.append(
                    ft.IconButton(
                        ft.Icons.OPEN_IN_FULL,
                        icon_size=12,
                        width=20,
                        height=18,
                        padding=0,
                        tooltip=TEXT["whole_value"],
                        on_click=lambda e: self._on_text(item.name, _whole(item)),
                    )
                )
            parts.append(ft.Text(item.type, size=11, color=muted, no_wrap=True))

        async def toggle(e: ft.Event | None) -> None:
            await self._toggle(item)

        return ft.Container(
            ft.Row(parts, spacing=6),
            padding=ft.Padding.only(left=4 + 14 * (len(item.path) - 1), right=12),
            height=22,
            on_click=toggle if item.ref else None,
        )
