"""What the main window shows with no project: New Project, Existing Project and what is new
(spec 2026-12-26-start-screen)."""

import asyncio
import shutil
from collections.abc import Awaitable, Callable, Iterable
from pathlib import Path

import flet as ft
import flet.canvas as cv

from pydei.designer import LIBRARIES, Project, with_needed

from . import projects
from .strings import RELEASES_URL, TEXT, WHATS_NEW
from .title_bar import menu, recent_menu, theme_menu, title_bar

_FRAME = (600, 340)


def _frame() -> cv.Canvas:
    """The two pieces of the logo, around the buttons."""
    width, height = _FRAME
    m, line = cv.Path.MoveTo, cv.Path.LineTo

    def piece(color: str, *elements) -> cv.Path:
        paint = ft.Paint(color=color, stroke_width=16, style=ft.PaintingStyle.STROKE)
        return cv.Path(list(elements), paint)

    curve = cv.Path.QuadraticTo
    return cv.Canvas(
        [
            piece(ft.Colors.PRIMARY, m(8, 188), line(8, 32), curve(8, 8, 32, 8), line(330, 8)),
            piece(
                ft.Colors.SECONDARY,
                m(width - 8, height - 188),
                line(width - 8, height - 32),
                curve(width - 8, height - 8, width - 32, height - 8),
                line(width - 330, height - 8),
            ),
        ],
        width=width,
        height=height,
    )


class StartScreen:
    """`choose()` shows it and answers the project to open."""

    def __init__(
        self,
        page: ft.Page,
        studio,
        has_git: bool | None = None,
        pick: Callable[[str], Awaitable[Path | None]] = projects.pick_folder,
    ) -> None:
        self.page = page
        self.studio = studio
        self.pick = pick
        self.chosen: asyncio.Future[Project] = asyncio.get_running_loop().create_future()
        self._busy = False
        if has_git is None:
            has_git = shutil.which("git") is not None
        self.use_git = ft.Checkbox(
            label=TEXT["use_git"],
            value=has_git,
            disabled=not has_git,
            active_color=ft.Colors.SECONDARY,
            check_color=ft.Colors.ON_SECONDARY,
            label_style=ft.TextStyle(size=15, weight=ft.FontWeight.W_600),
        )
        self.options = [
            self._option("standard_project", ft.Icons.FOLDER_OUTLINED, self.standard),
            self._option("blank_project", ft.Icons.INSERT_DRIVE_FILE_OUTLINED, self.blank),
            self._option("custom_project", ft.Icons.CHECKLIST, self.show_custom),
        ]
        self.picked: set[str] = set()  # by the person; what those need is marked too
        self.libraries = {key: self._library(key) for key in LIBRARIES}
        self.body = ft.Container(expand=True)
        self._start, self._new = self._start_view(), self._new_view()
        self._custom = self._custom_view()
        self.show_start()

    async def choose(self) -> Project:
        roots = projects.recent(self.studio.prefs)
        file_menu = menu(
            TEXT["menu_file"],
            [
                (TEXT["new_project"], self.show_new),
                (TEXT["existing_project"], self.existing),
                recent_menu(roots, self.recent),
                (TEXT["exit"], self.studio.request_close),
            ],
        )
        view_menu = menu(TEXT["menu_view"], [theme_menu(self.studio)])
        bar = title_bar(self.page, self.studio, [file_menu, view_menu])
        self.page.add(ft.Column([bar, self.body], expand=True, spacing=0))
        if self.studio.new_project:
            self.show_new()
        project = await self.chosen
        self.page.clean()
        return project

    def show_start(self, e: ft.Event | None = None) -> None:
        self.body.content = self._start
        self.page.update()

    def show_new(self, e: ft.Event | None = None) -> None:
        self.body.content = self._new
        self.page.update()

    def show_custom(self, e: ft.Event | None = None) -> None:
        self.body.content = self._custom
        self.page.update()

    async def _open(self, title: str | None, action: Callable, path: Path | None = None) -> None:
        """Ask for the folder and open what `action` finds there. One at a time: the folder
        dialog does not block the window."""
        if self._busy or self.chosen.done():
            return
        self._busy = True
        try:
            folder = path or await self.pick(title)
            project = await action(self.page, folder) if folder is not None else None
        finally:
            self._busy = False
        if project is not None:
            self.chosen.set_result(project)

    async def _find(self, page: ft.Page, folder: Path) -> Project | None:
        project = await projects.find(page, folder)
        if project is None:
            projects.forget(self.studio.prefs, folder)
        elif await projects.ask_trust(page, self.studio, project):
            return project
        return None

    async def existing(self, e: ft.Event | None = None) -> None:
        await self._open(TEXT["choose_project"], self._find)

    async def recent(self, root: Path) -> None:
        await self._open(None, self._find, root)

    async def standard(self, e: ft.Event | None = None) -> None:
        await self._create(LIBRARIES)

    async def blank(self, e: ft.Event | None = None) -> None:
        await self._create(None)

    async def custom(self, e: ft.Event | None = None) -> None:
        await self._create(set(self.picked))

    async def _create(self, libraries: Iterable[str] | None) -> None:
        async def create(page: ft.Page, folder: Path) -> Project | None:
            git = bool(self.use_git.value)
            return await projects.create(page, self.studio, folder, git, libraries)

        await self._open(TEXT["choose_new_folder"], create)

    def pick_library(self, key: str, picked: bool) -> None:
        """Mark a library and what it needs, which can't be unmarked while it is there."""
        (self.picked.add if picked else self.picked.discard)(key)
        marked = with_needed(self.picked)
        for name, box in self.libraries.items():
            box.value = name in marked
            box.disabled = name in with_needed(self.picked - {name})
        self.page.update()

    def _start_view(self) -> ft.Control:
        size = ft.TextStyle(size=15, weight=ft.FontWeight.W_600)
        style = ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=4),
            text_style=size,
            color=ft.Colors.ON_SURFACE,
            side=ft.BorderSide(1, ft.Colors.OUTLINE),
        )
        gold = ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=4),
            text_style=size,
            bgcolor=ft.Colors.SECONDARY,
            color=ft.Colors.ON_SECONDARY,
        )
        buttons = ft.Row(
            [
                ft.FilledButton(
                    TEXT["new_project"],
                    style=gold,
                    width=184,
                    height=48,
                    autofocus=True,
                    on_click=self.show_new,
                ),
                ft.OutlinedButton(
                    TEXT["existing_project"],
                    style=style,
                    width=184,
                    height=48,
                    on_click=self.existing,
                ),
            ],
            spacing=16,
            alignment=ft.MainAxisAlignment.CENTER,
        )
        title = ft.Text(TEXT["app_title"], size=32, weight=ft.FontWeight.W_600)
        center = ft.Stack(
            [
                _frame(),
                ft.Column(
                    [title, buttons],
                    spacing=32,
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    width=_FRAME[0],
                    height=_FRAME[1],
                ),
            ],
            width=_FRAME[0],
            height=_FRAME[1],
        )
        return ft.Row(
            [
                ft.Container(center, expand=True, alignment=ft.Alignment.CENTER),
                self._news(),
            ],
            spacing=0,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def _news(self) -> ft.Control:
        async def open_releases(e: ft.Event) -> None:
            await ft.UrlLauncher().launch_url(RELEASES_URL)

        news = [
            ft.Column(
                [
                    ft.Text(title, size=14, weight=ft.FontWeight.W_600),
                    ft.Text(text, size=13),
                ],
                spacing=2,
            )
            for title, text in WHATS_NEW
        ]
        version = TEXT["about_text"].splitlines()[0]
        return ft.Container(
            ft.Column(
                [
                    ft.Text(TEXT["whats_new"], size=20, weight=ft.FontWeight.W_600),
                    ft.Column(news, spacing=20, expand=True, scroll=ft.ScrollMode.AUTO),
                    ft.Row(
                        [
                            ft.Text(version, size=13, color=ft.Colors.ON_SURFACE_VARIANT),
                            ft.TextButton(TEXT["all_releases"], on_click=open_releases),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                ],
                spacing=20,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
            width=380,
            padding=ft.Padding.only(left=28, top=32, right=28, bottom=16),
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
            border=ft.Border.only(left=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT)),
        )

    def _option(self, name: str, icon: ft.IconData, on_click: Callable) -> ft.OutlinedButton:
        """A kind of project."""
        texts = [
            ft.Text(TEXT[name], size=16, weight=ft.FontWeight.W_600),
            ft.Text(TEXT[f"{name}_text"], size=14, weight=ft.FontWeight.NORMAL),
        ]
        return ft.OutlinedButton(
            content=ft.Row(
                [ft.Icon(icon, size=32), ft.Column(texts, spacing=4, expand=True)], spacing=20
            ),
            on_click=on_click,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=4),
                color=ft.Colors.ON_SURFACE,
                icon_color=ft.Colors.ON_SURFACE,
                bgcolor=ft.Colors.SECONDARY_CONTAINER,
                side=ft.BorderSide(1, ft.Colors.PRIMARY),
                padding=ft.Padding.symmetric(horizontal=20, vertical=18),
            ),
        )

    def _library(self, key: str) -> ft.Checkbox:
        return ft.Checkbox(
            label=TEXT[f"library_{key}"],
            value=False,
            active_color=ft.Colors.SECONDARY,
            check_color=ft.Colors.ON_SECONDARY,
            label_style=ft.TextStyle(size=15, weight=ft.FontWeight.W_600),
            on_change=lambda e: self.pick_library(key, bool(e.control.value)),
        )

    def _custom_view(self) -> ft.Control:
        """The title and the button stay in place; only the list scrolls."""
        rows = [
            ft.Row(
                [
                    ft.Container(box, width=170),
                    ft.Text(TEXT[f"library_{key}_text"], size=14, expand=True),
                ]
            )
            for key, box in self.libraries.items()
        ]
        choose = ft.FilledButton(
            TEXT["choose_folder"],
            on_click=self.custom,
            height=40,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=4),
                bgcolor=ft.Colors.SECONDARY,
                color=ft.Colors.ON_SECONDARY,
            ),
        )
        form = ft.Column(
            [
                ft.Row([ft.TextButton(TEXT["back"], ft.Icons.ARROW_BACK, on_click=self.show_new)]),
                ft.Text(TEXT["custom_project"], size=28, weight=ft.FontWeight.W_600),
                ft.Text(TEXT["custom_text"], size=14),
                ft.Container(
                    ft.Column(rows, spacing=4, scroll=ft.ScrollMode.AUTO),
                    border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                    border_radius=4,
                    padding=12,
                    expand=True,
                ),
                ft.Text(TEXT["custom_folder_next"], size=14),
                ft.Row([choose], alignment=ft.MainAxisAlignment.END),
            ],
            width=680,
            spacing=12,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        return ft.Container(form, alignment=ft.Alignment.CENTER, padding=32)

    def _new_view(self) -> ft.Control:
        git_text = TEXT["no_git"] if self.use_git.disabled else TEXT["use_git_text"]
        git = ft.Column(
            [
                self.use_git,
                ft.Container(ft.Text(git_text, size=13), padding=ft.Padding.only(left=40)),
            ],
            spacing=0,
        )
        form = ft.Column(
            [
                ft.Row(
                    [ft.TextButton(TEXT["back"], ft.Icons.ARROW_BACK, on_click=self.show_start)]
                ),
                ft.Text(TEXT["new_project"], size=28, weight=ft.FontWeight.W_600),
                git,
                *self.options,
                ft.Text(TEXT["folder_next"], size=14),
            ],
            width=680,
            spacing=12,
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        centered = ft.Column(
            [form], scroll=ft.ScrollMode.AUTO, alignment=ft.MainAxisAlignment.CENTER
        )
        return ft.Container(centered, alignment=ft.Alignment.CENTER, padding=32)
