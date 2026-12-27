"""What is around the form in the designer: its window, the zoom, the pan and the theme
(spec 2026-12-26-canvas-look)."""

import asyncio
from collections.abc import Callable

import flet as ft

from pydei.core import Node

from .assets import DOTS_PNG
from .keys import held_keys
from .preferences import Preferences
from .strings import TEXT
from .theme import MODES, mode_from_saved

LEVELS = (25, 50, 75, 100, 125, 150, 200, 300, 400)
MARGIN = 3000  # around the form: at 25% it still covers the screen, as InteractiveViewer needs
# What the border and the title bar of Windows take from the size of a Form.
# ponytail: measured at 125% (14.4 x 37.6); other scales differ by up to 2 pixels.
WINDOW = (14, 38)
_TITLE_BAR = 32
_CAPTION = 24
_AIR = 16  # around a form that fits
_WHEEL = 1.0015  # the zoom of each pixel of the wheel: 13% a notch


class CanvasView:
    """`control` shows the form given to `show`; `actions` go in the header of the panel."""

    def __init__(self, prefs: Preferences | None = None) -> None:
        self.prefs = prefs
        self.scale = 1.0
        self.mode = mode_from_saved(prefs.get("canvas_theme") if prefs else None)
        self.fresh = True  # another form: center it when its size is known
        self.in_scroll = False  # the wheel is over a container that scrolls
        self.on_zoom: Callable[[], None] = lambda: None
        self.fixed: list[ft.Control] = []  # what the zoom does not change
        self._view_size = self._frame_size = (0, 0)
        self._moving = asyncio.Lock()
        self._kept: tuple[float, float] | None = None
        self.inside = (0, 0)  # the form, without its window
        self._space = ft.Container(
            padding=MARGIN,
            image=ft.DecorationImage(src=DOTS_PNG.read_bytes(), repeat=ft.ImageRepeat.REPEAT),
        )
        # Its own zoom would also scroll what is under the mouse, without asking for Ctrl.
        self.viewer = ft.InteractiveViewer(
            self._space,
            constrained=False,
            scale_enabled=False,
            min_scale=LEVELS[0] / 100,
            max_scale=LEVELS[-1] / 100,
            on_size_change=self.on_view_size,
            expand=True,
        )
        self.control = ft.GestureDetector(self.viewer, on_scroll=self.on_wheel, expand=True)
        self._level = ft.Text("100%", size=12, width=36, text_align=ft.TextAlign.CENTER)
        self._modes = ft.PopupMenuButton(
            icon=ft.Icons.CONTRAST, icon_size=16, padding=0, tooltip=TEXT["canvas_theme"]
        )
        self._list_modes()
        self.actions = [
            _button(ft.Icons.REMOVE, "zoom_out", lambda e: self.step(-1)),
            ft.PopupMenuButton(
                self._level,
                padding=0,
                tooltip=TEXT["zoom_level"],
                items=[
                    ft.PopupMenuItem(f"{n}%", height=32, on_click=lambda e, n=n: self._to(n))
                    for n in LEVELS
                ],
            ),
            _button(ft.Icons.ADD, "zoom_in", lambda e: self.step(1)),
            _button(ft.Icons.FIT_SCREEN, "zoom_fit", lambda e: self.fit()),
            self._modes,
        ]

    def show(self, form: Node | None, content: ft.Control | None, on_title) -> None:
        """Draw `content`, the form, inside its window. A Dialog has only its box. Without
        `on_title`, what does not fit is cut, as in the app."""
        self.fixed.clear()
        self._space.content = self._frame(form, content, on_title) if form else None
        refresh(self._space)

    def change(self, form: Node) -> None:
        """The form on screen may have another name, title or size."""
        self._name.value = form.name
        if form.type == "Form":
            self._title.value = form.props.get("title", "")
        self.resize(form)

    def resize(self, form: Node) -> None:
        """Another size for the form on screen, which stays as it is."""
        width, height = _size(form)
        if form.type == "Form":
            self.inside = (max(width - WINDOW[0], 0), max(height - WINDOW[1], 0))
            self._sheet.width, self._sheet.height = self.inside
            self._bar.width = self.inside[0]
        self._framed.width = self.inside[0] + 2 if form.type == "Form" else width
        self._size_text.value = f"{width} × {height}"
        refresh(self._framed)

    def _frame(self, form: Node, content: ft.Control, on_title) -> ft.Control:
        is_form = form.type == "Form"
        # The form keeps the runtime's default look, whatever the Studio theme (as in Delphi).
        # The Card is a Material: it resets the default text style, which a theme alone does not.
        sheet = ft.Card(
            content,
            bgcolor=ft.Colors.SURFACE if is_form else ft.Colors.TRANSPARENT,
            elevation=0,
            margin=0,
            shape=ft.RoundedRectangleBorder(radius=0),
            clip_behavior=None if on_title else ft.ClipBehavior.HARD_EDGE,
        )
        parts = [sheet]
        if is_form:
            sheet.content = self._sheet = ft.Container(content)
            parts.insert(0, self._title_bar(form, on_title))
        muted = {"size": 12, "color": ft.Colors.ON_SURFACE_VARIANT, "no_wrap": True}
        name = self._name = ft.Text(form.name, left=0, bottom=6, **muted)
        size = self._size_text = ft.Text(right=0, bottom=6, **muted)
        caption = ft.Stack(
            [
                self.keep_size(name, ft.Alignment.BOTTOM_LEFT),
                self.keep_size(size, ft.Alignment.BOTTOM_RIGHT),
            ],
            height=_CAPTION,
            clip_behavior=ft.ClipBehavior.NONE,
        )
        self._themed = ft.Container(
            ft.Column(parts, spacing=0, tight=True),
            theme=ft.Theme(),
            theme_mode=self.mode,
            border=ft.Border.all(1, ft.Colors.OUTLINE) if is_form else None,
        )
        self._framed = ft.Column(
            [caption, self._themed],
            spacing=0,
            tight=True,
            on_size_change=self.on_frame_size,
        )
        self.resize(form)
        return self._framed

    def _title_bar(self, form: Node, on_title) -> ft.Control:
        icons = (ft.Icons.REMOVE, ft.Icons.CROP_SQUARE, ft.Icons.CLOSE)
        title = self._title = ft.Text(
            form.props.get("title", ""),
            size=12,
            color=ft.Colors.ON_SURFACE,
            no_wrap=True,
            overflow=ft.TextOverflow.ELLIPSIS,
            expand=True,
        )
        buttons = [ft.Icon(icon, size=14, color=ft.Colors.ON_SURFACE_VARIANT) for icon in icons]
        self._bar = ft.Container(
            ft.Row([title, *buttons], spacing=20),
            height=_TITLE_BAR,
            padding=ft.Padding.symmetric(horizontal=12),
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
        )
        return ft.GestureDetector(self._bar, on_tap=on_title) if on_title else self._bar

    def keep_size(self, control: ft.Control, corner: ft.Alignment) -> ft.Control:
        """The same size on the screen at any zoom. `corner` is what stays in its place."""
        control.scale = ft.Scale(1 / self.scale, alignment=corner)
        self.fixed.append(control)
        return control

    async def zoom_to(self, scale: float, at: tuple[float, float] | None = None) -> None:
        """`at`: the point of the view that stays where it is, by default its center."""
        x, y = at or (self._view_size[0] / 2, self._view_size[1] / 2)
        await self._go(scale, lambda left, top, by: (x - (x - left) * by, y - (y - top) * by))

    async def _to(self, level: int) -> None:
        await self.zoom_to(level / 100)

    async def step(self, way: int) -> None:
        """To the next level, or to the previous one with `way` -1."""
        now = self.scale * 100
        further = [n for n in LEVELS[::way] if (n - now) * way > 0.5]
        await self._to(further[0] if further else LEVELS[::way][-1])

    async def fit(self) -> None:
        """The whole form in the middle, never larger than it is."""
        view, frame = self._view_size, self._frame_size
        scale = min(1, *((v - 2 * _AIR) / f for v, f in zip(view, frame, strict=True) if f))

        def middle(left: float, top: float, by: float) -> tuple[float, float]:
            return tuple(
                (v - f * self.scale) / 2 - MARGIN * self.scale
                for v, f in zip(view, frame, strict=True)
            )

        await self._go(scale, middle)

    async def _go(self, scale: float, place) -> None:
        """`place`: the new corner, from the present one and what multiplies the zoom."""
        self.scale = scale = min(max(scale, LEVELS[0] / 100), LEVELS[-1] / 100)
        async with self._moving:  # the turns of the wheel come faster than the answers
            now = await self.viewer.get_transform()
            left, top, by = now.translation_x, now.translation_y, scale / now.scale
            new_left, new_top = place(left, top, by)
            await self.viewer.zoom(by)
            await self.viewer.pan((new_left - left) / scale, (new_top - top) / scale)
        self._level.value = f"{round(scale * 100)}%"
        refresh(self._level)
        for control in self.fixed:
            control.scale.scale = 1 / self.scale
            refresh(control)
        self.on_zoom()

    async def on_wheel(self, e: ft.ScrollEvent) -> None:
        ctrl, shift = held_keys()
        in_scroll, self.in_scroll = self.in_scroll, False
        by = e.scroll_delta.y
        if ctrl:
            at = (e.local_position.x, e.local_position.y)
            await self.zoom_to(self.scale * _WHEEL**-by, at)
        elif not in_scroll:
            by = -by / self.scale
            await self.viewer.pan(by if shift else 0, 0 if shift else by)

    def start_again(self) -> None:
        """It was hidden, and shows another form: wait for both sizes to center it."""
        self._view_size = self._frame_size = (0, 0)
        self.fresh = True

    @property
    def content_height(self) -> float:
        """Of the box of a dialog, which has no title bar."""
        return self._frame_size[1] - _CAPTION

    async def keep(self) -> None:
        """Before it is hidden: Flutter forgets the zoom and the position."""
        now = await self.viewer.get_transform()
        self._kept = (now.translation_x, now.translation_y)

    async def on_view_size(self, e: ft.LayoutSizeChangeEvent) -> None:
        self._view_size = (e.width, e.height)
        if self._kept is not None:
            corner, self._kept = self._kept, None
            await self._go(self.scale, lambda left, top, by: corner)
        await self._open()

    async def on_frame_size(self, e: ft.LayoutSizeChangeEvent) -> None:
        self._frame_size = (e.width, e.height)
        await self._open()

    async def _open(self) -> None:
        if self.fresh and all(self._view_size) and all(self._frame_size):
            self.fresh, self._kept = False, None
            await self.fit()

    def set_mode(self, mode: ft.ThemeMode) -> None:
        if mode == self.mode:
            return
        self.mode = mode
        if self._space.content is not None:
            self._themed.theme_mode = mode
            refresh(self._themed)
        self._list_modes()
        refresh(self._modes)
        if self.prefs is not None:
            self.prefs.set("canvas_theme", next(k for k, m in MODES.items() if m == mode))

    def _list_modes(self) -> None:
        self._modes.items = [
            ft.PopupMenuItem(
                TEXT[f"theme_{name}"],
                checked=MODES[name] == self.mode,
                height=32,
                on_click=lambda e, name=name: self.set_mode(MODES[name]),
            )
            for name in ("system", "light", "dark")
        ]


def _size(form: Node) -> tuple[int, int | str]:
    if form.type == "Form":
        return form.props.get("width", 800), form.props.get("height", 600)
    return form.props.get("width", 400), form.props.get("height", TEXT["automatic"])


def _button(icon: ft.IconData, name: str, action) -> ft.IconButton:
    size = {"icon_size": 16, "width": 28, "height": 18, "padding": 0}
    return ft.IconButton(icon, tooltip=TEXT[name], on_click=action, **size)


def refresh(control: ft.Control) -> None:
    try:
        control.update()
    except RuntimeError:  # not on the page yet
        pass
