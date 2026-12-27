"""Find and Replace in Files panel of the side bar (specs 2026-12-13-search-replace and
2026-12-26-find-replace).

The search itself is `pydei.designer.search`; it runs in a worker thread, and a newer search
cancels the older one and drops its results.
"""

import asyncio
import threading
import traceback
from collections.abc import Awaitable, Callable
from pathlib import Path

import flet as ft

from pydei.designer import (
    MAX_RESULTS,
    Match,
    SearchError,
    TextFileError,
    compile_query,
    replaceable,
    replacement,
    search_project,
)

from .dialogs import ask, show_message
from .editor_area import EditorArea
from .strings import TEXT

_PAUSE = 0.3  # seconds of no typing before searching
_BEFORE = 20  # characters shown before the match: the panel is narrow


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


def _by_file(matches: list[Match]) -> dict[Path, list[Match]]:
    files: dict[Path, list[Match]] = {}
    for match in matches:
        files.setdefault(match.path, []).append(match)
    return files


def _small_button(icon: ft.IconData, tooltip: str, on_click) -> ft.IconButton:
    return ft.IconButton(
        icon, icon_size=14, width=20, height=20, padding=0, tooltip=tooltip, on_click=on_click
    )


class SearchPanel:
    def __init__(
        self,
        root: Path,
        on_open: Callable[[Match], Awaitable[None]],
        page: ft.Page | None = None,
        editor: EditorArea | None = None,
    ) -> None:
        self.root = root
        self.on_open = on_open
        self.page = page
        self.editor = editor
        self.replacing = False  # the replace field is open
        self.matches: list[Match] = []  # the ones shown
        self.collapsed: set[Path] = set()
        self._shown: list | None = None  # what the list was drawn from
        self._generation = 0
        self._cancel = threading.Event()
        self._timer: asyncio.Task | None = None
        self.field = self._text_field("search")
        self.replace_field = self._text_field("replace_with")
        self.include = self._text_field("files_include")
        self.exclude = self._text_field("files_exclude")
        self.case = _option(ft.Icons.TEXT_FIELDS, TEXT["match_case"], self._search_now)
        self.word = _option(ft.Icons.SHORT_TEXT, TEXT["whole_word"], self._search_now)
        self.regex = _option(ft.Icons.DATA_OBJECT, TEXT["use_regex"], self._search_now)
        self.arrow = _small_button(
            ft.Icons.CHEVRON_RIGHT, TEXT["toggle_replace"], self._toggle_replace
        )
        self.replace_all = ft.TextButton(
            TEXT["replace_all"], on_click=self.on_replace_all, visible=False, disabled=True
        )
        self.replace_row = ft.Row([ft.Container(width=20), self.replace_field], visible=False)
        self.replace_row.spacing = 0
        self.status = ft.Text("", size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self.results = ft.ListView(expand=True, spacing=0)
        self.control = ft.Column(
            [
                ft.Row([self.arrow, self.field], spacing=0),
                self.replace_row,
                ft.Row(
                    [
                        self.case,
                        self.word,
                        self.regex,
                        ft.Container(expand=True),
                        self.replace_all,
                    ],
                    spacing=0,
                ),
                ft.Row([self.include]),
                ft.Row([self.exclude]),
                self.status,
                self.results,
            ],
            expand=True,
            spacing=4,
        )

    def _text_field(self, hint: str) -> ft.TextField:
        return ft.TextField(
            hint_text=TEXT[hint],
            dense=True,
            expand=True,
            text_size=13,
            content_padding=ft.Padding.symmetric(horizontal=8, vertical=8),
            on_change=self._on_change,
            on_submit=lambda e: self._search_now(),
        )

    async def focus(self) -> None:
        try:
            await self.field.focus()
        except RuntimeError:  # not on the page yet
            pass

    def show_replace(self, replacing: bool) -> None:
        self.replacing = replacing
        self.arrow.icon = ft.Icons.EXPAND_MORE if replacing else ft.Icons.CHEVRON_RIGHT
        self.replace_row.visible = self.replace_all.visible = replacing
        self._update()

    def _toggle_replace(self, e: ft.Event | None) -> None:
        self.show_replace(not self.replacing)
        self._search_now()  # the results show or hide the new text

    def _search_now(self) -> None:
        """Enter, or an option changed: don't wait for a pause in the typing."""
        if self._timer is not None:
            self._timer.cancel()
        self._timer = asyncio.get_running_loop().create_task(self.search(self.field.value))

    def _on_change(self, e: ft.Event | None) -> None:
        self.refresh()

    def refresh(self) -> None:
        """Search again after a pause: something typed here, in a tab, or changed on disk."""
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
            texts = await self.editor.unsaved_texts() if self.editor is not None else {}
            matches, truncated = await asyncio.to_thread(
                search_project,
                self.root,
                pattern,
                cancel,
                include=self.include.value or "",
                exclude=self.exclude.value or "",
                texts=texts,
            )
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
        self._show(matches, status, truncated)

    def _show(self, matches: list[Match], status: str, truncated: bool = False) -> None:
        self.status.value = status
        self.matches = matches
        self.replace_all.disabled = truncated or not any(replaceable(m.path) for m in matches)
        # drawing again would scroll the list back to the top
        shown = [self.replacing and (self.replace_field.value, self.regex.selected)]
        shown += [(m, m.found.string) for m in matches]
        if shown != self._shown:
            self._shown = shown
            self.results.controls = [self._group(*item) for item in _by_file(matches).items()]
        self._update()

    def _update(self) -> None:
        try:
            self.control.update()
        except RuntimeError:  # not on the page yet
            pass

    # Results

    def _group(self, path: Path, found: list[Match]) -> ft.Control:
        name = path.relative_to(self.root).as_posix()
        can_replace = self.replacing and replaceable(path)
        body = ft.Column(
            [self._row(m, can_replace) for m in found],
            spacing=0,
            visible=path not in self.collapsed,
        )

        def toggle(e: ft.Event | None) -> None:
            self.collapsed ^= {path}
            body.visible = path not in self.collapsed
            try:
                body.update()
            except RuntimeError:
                pass

        parts = [
            ft.Text(name, weight=ft.FontWeight.BOLD, expand=True, no_wrap=True),
            ft.Text(str(len(found)), size=12),
        ]
        if can_replace:
            button = _small_button(
                ft.Icons.FIND_REPLACE, TEXT["replace_file"], self._replacer(found)
            )
            parts.append(button)
        header = ft.Container(
            ft.Row(parts, spacing=4),
            data=name,
            padding=ft.Padding.symmetric(vertical=2, horizontal=4),
            on_click=toggle,
        )
        return ft.Column([header, body], spacing=0)

    def _row(self, match: Match, can_replace: bool) -> ft.Control:
        before = match.text[: match.start].lstrip()
        if len(before) > _BEFORE:
            before = "…" + before[-_BEFORE:]
        end = match.start + len(match.found.group())
        old = ft.TextStyle(weight=ft.FontWeight.BOLD)
        new = ""
        if can_replace:
            old = ft.TextStyle(color=ft.Colors.ERROR, decoration=ft.TextDecoration.LINE_THROUGH)
            new = replacement(match.found, self.replace_field.value or "", self.regex.selected)
        spans = [
            ft.TextSpan(before),
            ft.TextSpan(match.text[match.start : end], style=old),
            ft.TextSpan(
                new.replace("\n", "⏎"),
                style=ft.TextStyle(weight=ft.FontWeight.BOLD, color=ft.Colors.PRIMARY),
            ),
            ft.TextSpan(match.text[end:]),
        ]

        async def click(e: ft.Event | None) -> None:
            await self.on_open(match)

        parts = [
            ft.Text(str(match.line), size=12, color=ft.Colors.ON_SURFACE_VARIANT, width=36),
            ft.Text(spans=spans, size=12, no_wrap=True, expand=True),
        ]
        if can_replace:
            button = _small_button(
                ft.Icons.FIND_REPLACE, TEXT["replace_one"], self._replacer([match])
            )
            parts.append(button)
        return ft.Container(
            ft.Row(parts, spacing=4),
            data=match,
            padding=ft.Padding.only(left=12, right=4),
            on_click=click,
        )

    # Replacing

    def _replacer(self, matches: list[Match]) -> Callable[[ft.Event | None], Awaitable[None]]:
        async def click(e: ft.Event | None) -> None:
            await self._replace(matches)

        return click

    async def on_replace_all(self, e: ft.Event | None) -> None:
        await self.search(self.field.value)  # what is asked about is what is on the screen
        if not self.replace_all.disabled:
            await self._replace([m for m in self.matches if replaceable(m.path)])

    async def _replace(self, matches: list[Match]) -> None:
        template, regex = self.replace_field.value or "", self.regex.selected
        files = _by_file(matches)
        if len(matches) > 1:
            prompt = TEXT["replace_prompt" if template else "remove_prompt"]
            message = prompt.format(results=len(matches), files=len(files), text=template)
            if closed := sum(not self.editor.is_open(path) for path in files):
                message += "\n\n" + TEXT["replace_closed"].format(count=closed)
            yes, no = TEXT["replace"], TEXT["cancel"]
            if not await ask(self.page, TEXT["replace_in_files"], message, yes, no):
                return
        problems, skipped = [], []
        for path, found in files.items():
            try:
                if not await self.editor.replace(path, found, template, regex):
                    skipped.append(path.relative_to(self.root).as_posix())
            except (TextFileError, OSError) as exc:
                problems.append(str(exc))
        if skipped:
            problems.append(TEXT["replace_skipped"].format(files=", ".join(skipped)))
        if problems:
            show_message(self.page, "\n".join(problems))
        await self.search(self.field.value)
