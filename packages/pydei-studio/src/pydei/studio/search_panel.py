"""Find in Files panel of the side bar (spec 2026-12-13-search-replace).

The search itself is `pydei.designer.search`; it runs in a worker thread, and a newer search
cancels the older one and drops its results.
"""

import asyncio
import threading
import traceback
from collections.abc import Awaitable, Callable
from pathlib import Path

import flet as ft

from pydei.designer import MAX_RESULTS, Match, SearchError, compile_query, search_project

from .strings import TEXT

_PAUSE = 0.3  # seconds of no typing before searching


def _option(icon: ft.IconData, tooltip: str, on_toggle: Callable[[], None]) -> ft.IconButton:
    button = ft.IconButton(icon, icon_size=16, tooltip=tooltip, selected=False)
    button.style = ft.ButtonStyle(bgcolor={ft.ControlState.SELECTED: ft.Colors.SECONDARY_CONTAINER})

    def toggle(e: ft.Event) -> None:
        button.selected = not button.selected
        try:
            button.update()
        except RuntimeError:  # not on the page yet
            pass
        on_toggle()

    button.on_click = toggle
    return button


class SearchPanel:
    def __init__(self, root: Path, on_open: Callable[[Match], Awaitable[None]]) -> None:
        self.root = root
        self.on_open = on_open
        self._generation = 0
        self._cancel = threading.Event()
        self._timer: asyncio.Task | None = None
        self.field = ft.TextField(
            hint_text=TEXT["search"],
            dense=True,
            expand=True,
            on_change=self._on_change,
            on_submit=lambda e: self._search_now(),
        )
        self.case = _option(ft.Icons.TEXT_FIELDS, TEXT["match_case"], self._search_now)
        self.word = _option(ft.Icons.SHORT_TEXT, TEXT["whole_word"], self._search_now)
        self.regex = _option(ft.Icons.DATA_OBJECT, TEXT["use_regex"], self._search_now)
        self.status = ft.Text("", size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self.results = ft.ListView(expand=True, spacing=0)
        self.control = ft.Column(
            [
                ft.Row([self.field], spacing=0),
                ft.Row([self.case, self.word, self.regex], spacing=0),
                self.status,
                self.results,
            ],
            expand=True,
            spacing=4,
        )

    async def focus(self) -> None:
        try:
            await self.field.focus()
        except RuntimeError:  # not on the page yet
            pass

    def _search_now(self) -> None:
        """Enter, or an option changed: don't wait for a pause in the typing."""
        if self._timer is not None:
            self._timer.cancel()
        self._timer = asyncio.get_running_loop().create_task(self.search(self.field.value))

    def _on_change(self, e: ft.Event | None) -> None:
        if self._timer is not None:
            self._timer.cancel()
        self._timer = asyncio.get_running_loop().create_task(self._after_pause())

    async def _after_pause(self) -> None:
        await asyncio.sleep(_PAUSE)
        await self.search(self.field.value)

    async def search(self, query: str | None) -> None:
        self._cancel.set()  # stop the older search
        self._cancel = cancel = threading.Event()
        self._generation += 1
        generation = self._generation
        query = query or ""
        if not query.strip():
            self._show([], "")
            return
        try:
            pattern = compile_query(
                query, self.case.selected, self.word.selected, self.regex.selected
            )
        except SearchError as exc:
            self._show([], str(exc))
            return
        error = None
        try:
            matches, truncated = await asyncio.to_thread(search_project, self.root, pattern, cancel)
        except Exception as exc:
            traceback.print_exc()
            error = exc
        if generation != self._generation:  # a newer search started meanwhile
            return
        if error is not None:
            self._show([], TEXT["search_failed"].format(error=error))
            return
        if truncated:
            status = TEXT["results_truncated"].format(limit=MAX_RESULTS)
        elif matches:
            files = len({m.path for m in matches})
            status = TEXT["results_summary"].format(results=len(matches), files=files)
        else:
            status = TEXT["no_results"]
        self._show(self._groups(matches, pattern), status)

    def _show(self, groups: list[ft.Control], status: str) -> None:
        self.results.controls = groups
        self.status.value = status
        try:
            self.control.update()
        except RuntimeError:  # not on the page yet
            pass

    def _groups(self, matches: list[Match], pattern) -> list[ft.Control]:
        by_file: dict[Path, list[Match]] = {}
        for match in matches:
            by_file.setdefault(match.path, []).append(match)
        groups = []
        for path, found in by_file.items():
            body = ft.Column([self._row(m, pattern) for m in found], spacing=0)
            name = path.relative_to(self.root).as_posix()
            header = ft.Container(
                ft.Row(
                    [
                        ft.Text(name, weight=ft.FontWeight.BOLD, expand=True, no_wrap=True),
                        ft.Text(str(len(found)), size=12),
                    ]
                ),
                data=name,
                padding=ft.Padding.symmetric(vertical=2, horizontal=4),
                on_click=self._toggler(body),
            )
            groups.append(ft.Column([header, body], spacing=0))
        return groups

    def _toggler(self, body: ft.Column) -> Callable[[ft.Event | None], None]:
        def toggle(e: ft.Event | None) -> None:
            body.visible = not body.visible
            try:
                body.update()
            except RuntimeError:
                pass

        return toggle

    def _row(self, match: Match, pattern) -> ft.Control:
        spans = [ft.TextSpan(match.text)]
        # the snippet may be cut, so the match is found again inside it for the bold part
        found = pattern.search(match.text)
        if found is not None and found.end() > found.start():
            text, start, end = match.text, found.start(), found.end()
            bold = ft.TextStyle(weight=ft.FontWeight.BOLD)
            spans = [
                ft.TextSpan(text[:start]),
                ft.TextSpan(text[start:end], style=bold),
                ft.TextSpan(text[end:]),
            ]

        async def click(e: ft.Event | None) -> None:
            await self.on_open(match)

        return ft.Container(
            ft.Row(
                [
                    ft.Text(str(match.line), size=12, color=ft.Colors.ON_SURFACE_VARIANT, width=36),
                    ft.Text(spans=spans, size=12, no_wrap=True, expand=True),
                ],
                spacing=4,
            ),
            data=match,
            padding=ft.Padding.only(left=12),
            on_click=click,
        )
