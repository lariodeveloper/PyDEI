"""The form alive in the designer, in any size, without the user's code
(spec 2026-12-26-preview)."""

from pathlib import Path
from types import SimpleNamespace

import flet as ft

from pydei.core import FormDocument, FormError, Node, dumps, load_form, loads
from pydei.runtime import dialog, table
from pydei.runtime.form import Form

from .canvas_view import CanvasView, refresh
from .design_area import find_image, root_box, sample_chart, sample_rows, show_place
from .preferences import Preferences
from .strings import TEXT

SIZES = ((800, 600), (1024, 768), (1280, 720), (1366, 768), (1920, 1080))
_SMALLEST = 100
_LARGEST = 4000
_GRIP = 10


class PreviewForm(Form):
    """A form of the runtime from an open document, without its class: no method runs."""

    def __init__(self, doc: FormDocument, project: Path, path: Path, around: tuple = ()) -> None:
        """`path`: of its file. `around`: the ones of the forms it is inside of."""
        self._doc = doc
        self.page = None
        self.components = {}
        self.controls = [self._build(doc.form)]
        for component in self.components.values():
            if component.type == "Image":
                find_image(project, component.control, component._box)
            elif component.type == "Table":  # the real ones come from the code
                sample_rows(component.control)
            elif component.type == "Chart":
                sample_chart(component.control)
            elif component.type == "FormView":
                name = component._values["form"]
                screen = path.with_name(f"{name}.pydeiform")
                try:
                    if not name or screen in (path, *around):
                        raise FormError("There is nothing to show")
                    inner = load_form(screen)[0]
                    component._place(PreviewForm(inner, project, screen, (path, *around)))
                except (FormError, OSError):
                    show_place(component.name, name, component.control)

    def handler(self, name: str) -> None:
        return None


class Preview:
    """`control` shows the form given to `open`; `actions` go in the header of the panel."""

    def __init__(self, prefs: Preferences | None = None) -> None:
        self.view = CanvasView(prefs)
        self.view.on_zoom = self._fit_grips
        self.control = self.view.control
        self.form: PreviewForm | None = None
        self.box: ft.Container | None = None  # the background of the form
        self.grips: list[ft.Container] = []
        self.width, self.height = (
            ft.TextField(
                width=64,
                height=28,
                text_size=12,
                content_padding=ft.Padding.symmetric(horizontal=8),
                text_align=ft.TextAlign.CENTER,
                tooltip=TEXT[name],
                on_submit=self.on_typed,
                on_blur=self.on_typed,
            )
            for name in ("preview_width", "preview_height")
        )
        self._by = ft.Text("×", size=12)
        self.sizes = ft.PopupMenuButton(
            icon=ft.Icons.ASPECT_RATIO, icon_size=16, padding=0, tooltip=TEXT["preview_size"]
        )
        self.actions = [self.sizes, self.width, self._by, self.height, *self.view.actions]

    @property
    def _root(self) -> Node:
        return self.form._doc.form

    @property
    def size(self) -> tuple[int, int | None]:
        """Of the window. A dialog can have the height of its content: None."""
        props = self._root.props
        if self._root.type == "Dialog":
            return props.get("width", 400), props.get("height")
        return props.get("width", 800), props.get("height", 600)

    def open(self, doc: FormDocument, project: Path, path: Path) -> None:
        """Start again from `doc`, which is only read. `path`: of its file."""
        self._project, self._path = project, path
        table.focused = None  # it could be a control of the last one
        self._build(loads(dumps(doc)))
        is_form = self._root.type == "Form"
        fixed = not self._root.props.get("resizable", True)
        for control in (self.sizes, self.width, self._by, self.height):
            control.visible, control.disabled = is_form, fixed
        first, *others = dict.fromkeys((self.size, *SIZES))
        text = TEXT["form_size"].format(width=first[0], height=first[1])
        self.sizes.items = [
            ft.PopupMenuItem(name, height=32, on_click=lambda e, size=size: self._choose(*size))
            for name, size in ((text, first), *((f"{w} × {h}", (w, h)) for w, h in others))
        ]
        self.view.start_again()

    async def press(self, key: str) -> None:
        """A key for the form, as in the app."""
        e = SimpleNamespace(key=key, ctrl=False, alt=False, shift=False)
        await dialog.on_key(e, self.form)

    def _build(self, doc: FormDocument) -> None:
        self.form = PreviewForm(doc, self._project, self._path)
        self.box = root_box(doc.form, self.form.controls[0])
        movable = doc.form.props.get("resizable", True)
        ways = ((1, 0), (0, 1), (1, 1)) if movable else ()
        self.grips = [self._grip(*way) for way in ways]
        self._fit_grips()
        content = ft.Stack([self.box, *self.grips], fit=ft.StackFit.PASS_THROUGH)
        self.view.show(doc.form, content, None)
        self._write_size()

    def _fit_grips(self) -> None:
        """The same size on the screen at any zoom."""
        for grip in self.grips:
            square = grip.content.content
            square.width = square.height = _GRIP / self.view.scale
            refresh(grip)

    def _write_size(self) -> None:
        for field, value in zip((self.width, self.height), self.size, strict=True):
            field.value = str(value)
            refresh(field)

    def set_size(self, width: int, height: int | None) -> None:
        """What was typed in the form stays."""
        props = self._root.props
        automatic = props.get("height") is None
        for name, value in (("width", width), ("height", height)):
            if value is not None:
                least = max(props.get(f"min_{name}") or 0, _SMALLEST)
                props[name] = max(min(value, _LARGEST), least)
        if self._root.type == "Dialog":
            if automatic and height is not None:  # now its components can fill it: draw it again
                self._build(self.form._doc)
                return
            self.box.width, self.box.height = self.size
        self.view.resize(self._root)
        self._write_size()

    def _choose(self, width: int, height: int) -> None:
        """Unlike with a handle, one that does not fit makes the zoom smaller."""
        before = self.size
        self.set_size(width, height)
        self.view.fresh = self.size != before

    def on_typed(self, e: ft.Event | None) -> None:
        try:
            size = int(self.width.value), int(self.height.value)
        except ValueError:
            size = self.size
        if size == self.size:
            self._write_size()
        else:
            self._choose(*size)

    def _grip(self, x: int, y: int) -> ft.Container:
        """A square at the right (`x`), at the bottom (`y`) or in the corner."""
        start = size = (0, 0)

        def on_down(e: ft.DragDownEvent) -> None:
            nonlocal start, size
            start = (e.global_position.x, e.global_position.y)
            # A dialog with an automatic height has the one on the screen.
            size = (self.size[0], self.size[1] or self.view.content_height)

        def on_update(e: ft.DragUpdateEvent | ft.DragEndEvent) -> None:
            width = size[0] + x * (e.global_position.x - start[0]) / self.view.scale
            height = size[1] + y * (e.global_position.y - start[1]) / self.view.scale
            self.set_size(round(width), round(height) if y else self.size[1])

        cursors = {
            (1, 0): ft.MouseCursor.RESIZE_LEFT_RIGHT,
            (0, 1): ft.MouseCursor.RESIZE_UP_DOWN,
            (1, 1): ft.MouseCursor.RESIZE_UP_LEFT_DOWN_RIGHT,
        }
        square = ft.GestureDetector(
            ft.Container(bgcolor=ft.Colors.PRIMARY),
            mouse_cursor=cursors[x, y],
            on_pan_down=on_down,
            on_pan_update=on_update,
            on_pan_end=on_update,  # the last movement comes only here
        )
        place = {"left": None if x else 0, "top": None if y else 0, "right": 0, "bottom": 0}
        return ft.Container(square, alignment=ft.Alignment(x, y), **place)
