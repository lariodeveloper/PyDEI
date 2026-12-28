"""Dialogs that choose a value for the Object Inspector."""

import asyncio
import colorsys
from collections.abc import Callable, Mapping, Sequence
from datetime import date
from pathlib import Path

import flet as ft

from pydei.core import (
    COLOR_ROLES,
    COLUMN_FORMATS,
    TEXT_ALIGN,
    PropSpec,
    check_value,
    get_spec,
    shortcut_text,
)
from pydei.designer import IMAGE_TYPES, FileOpError, add_image, assets_dir, list_images, ops
from pydei.runtime.dates import calendar, chosen_date
from pydei.runtime.renderer import flet_color

from .fonts import installed_fonts
from .strings import MASKS, TEXT

_ICONS_SHOWN = 120
# What the applications of Windows have most.
COMMON_ICONS = (
    *("add", "edit", "delete", "save", "close", "check", "cancel", "search", "refresh", "undo"),
    *("redo", "content_copy", "content_cut", "content_paste", "print", "folder", "folder_open"),
    *("description", "file_open", "note_add", "upload", "download", "attach_file", "share"),
    *("home", "settings", "person", "group", "backup", "badge", "lock", "logout", "login"),
    *("arrow_back", "arrow_forward", "arrow_upward", "arrow_downward", "menu", "more_vert"),
    *("filter_alt", "sort", "list", "table_chart", "bar_chart", "pie_chart", "calendar_month"),
    *("schedule", "email", "phone", "chat", "notifications", "star", "favorite", "bookmark"),
    *("attach_money", "payments", "receipt_long", "account_balance", "credit_card", "savings"),
    *("shopping_cart", "store", "inventory_2", "local_shipping", "qr_code", "calculate"),
    *("info", "help", "warning", "error", "visibility", "visibility_off", "link", "image"),
    *("play_arrow", "pause", "stop", "build", "cloud", "language", "location_on", "exit_to_app"),
)
_HUES = 12
_LIGHTNESS = (0.9, 0.75, 0.6, 0.45, 0.3)


def _fixed_colors() -> list[list[str]]:
    """A row of greys, from white to black, and one row of hues for each lightness."""

    def color(hue: float, light: float, saturation: float) -> str:
        return "#" + "".join(
            f"{round(c * 255):02x}" for c in colorsys.hls_to_rgb(hue, light, saturation)
        )

    greys = [color(0, 1 - i / (_HUES - 1), 0) for i in range(_HUES)]
    return [greys, *([color(i / _HUES, light, 0.7) for i in range(_HUES)] for light in _LIGHTNESS)]


FIXED_COLORS = _fixed_colors()


def color_square(value: str | None, size: int = 16) -> ft.Control:
    """The color as the app shows it, whatever the Studio's theme; crossed out if automatic."""
    if value is None:
        return ft.Icon(ft.Icons.FORMAT_COLOR_RESET, size=size, color=ft.Colors.ON_SURFACE_VARIANT)
    return ft.Container(
        ft.Container(
            width=size,
            height=size,
            bgcolor=flet_color(value),
            border_radius=3,
            border=ft.Border.all(1, ft.Colors.OUTLINE),
        ),
        theme=ft.Theme(),
        theme_mode=ft.ThemeMode.SYSTEM,
    )


async def _choose(
    page: ft.Page,
    title: str,
    content: Callable,
    empty: str = TEXT["set_automatic"],
    accept: Callable | None = None,
) -> object | None:
    """Show a dialog with `content(choose)`. None is cancelled. The first button is `empty`, for
    "", or an OK that does `accept(choose)`."""
    future: asyncio.Future[object | None] = asyncio.get_running_loop().create_future()

    def close(value: object | None) -> None:
        if not future.done():
            future.set_result(value)
            page.pop_dialog()

    first = ft.TextButton(empty, on_click=lambda e: close(""))
    if accept is not None:
        first = ft.TextButton(TEXT["ok"], on_click=lambda e: accept(close))
    page.show_dialog(
        ft.AlertDialog(
            title=ft.Text(title),
            content=content(close),
            actions=[first, ft.TextButton(TEXT["cancel"], on_click=lambda e: close(None))],
            # A click outside closes it without a button.
            on_dismiss=lambda e: future.done() or future.set_result(None),
        )
    )
    return await future


async def pick_color(page: ft.Page, current: str | None) -> str | None:
    def content(choose: Callable[[str], None]) -> ft.Control:
        def named(role: str) -> ft.Control:
            text = ft.Text(role, size=12, no_wrap=True, color=ft.Colors.ON_SURFACE)
            text.weight = ft.FontWeight.BOLD if role == current else None
            return ft.TextButton(
                ft.Row([color_square(role), text], spacing=8),
                width=205,
                height=30,
                on_click=lambda e: choose(role),
            )

        def fixed(color: str) -> ft.Control:
            return ft.IconButton(
                color_square(color, 22),
                width=28,
                height=28,
                padding=0,
                tooltip=color,
                on_click=lambda e: choose(color),
            )

        return ft.Column(
            [
                ft.Text(TEXT["theme_colors"], size=12, weight=ft.FontWeight.W_600),
                ft.Row([named(role) for role in COLOR_ROLES], wrap=True, spacing=0, run_spacing=0),
                ft.Text(TEXT["fixed_colors"], size=12, weight=ft.FontWeight.W_600),
                *(ft.Row([fixed(color) for color in row], spacing=0) for row in FIXED_COLORS),
            ],
            width=640,
            tight=True,
            spacing=2,
            scroll=ft.ScrollMode.AUTO,
        )

    return await _choose(page, TEXT["choose_color"], content)


async def pick_font(page: ft.Page, current: str) -> str | None:
    fonts = installed_fonts()

    def content(choose: Callable[[str], None]) -> ft.Control:
        names = ft.ListView(expand=True, item_extent=34)

        def line(name: str) -> ft.Control:
            text = ft.Text(name, size=15, no_wrap=True, color=ft.Colors.ON_SURFACE)
            text.font_family = None if fonts[name] else name  # symbols cannot be read
            text.weight = ft.FontWeight.BOLD if name == current else None
            return ft.TextButton(ft.Row([text]), on_click=lambda e: choose(name))

        def show(e: ft.Event | None) -> None:
            wanted = (search.value or "").strip().lower()
            names.controls = [line(name) for name in fonts if wanted in name.lower()]
            if e is not None:
                names.update()

        search = ft.TextField(
            hint_text=TEXT["search_fonts"],
            prefix_icon=ft.Icons.SEARCH,
            dense=True,
            text_size=13,
            autofocus=True,
            on_change=show,
        )
        show(None)
        stretch = ft.CrossAxisAlignment.STRETCH
        return ft.Column([search, names], width=360, height=420, horizontal_alignment=stretch)

    return await _choose(page, TEXT["choose_font"], content)


async def pick_image(page: ft.Page, current: str | None, root: Path) -> str | None:
    """A file of src/assets, or one copied to it."""

    def content(choose: Callable[[str], None]) -> ft.Control:
        error = ft.Text(size=12, color=ft.Colors.ERROR)

        def line(src: str) -> ft.Control:
            text = ft.Text(src, size=13, no_wrap=True, color=ft.Colors.ON_SURFACE)
            text.weight = ft.FontWeight.BOLD if src == current else None
            # A small copy in memory, whatever the size of the photo.
            picture = ft.Image(str(assets_dir(root) / src), width=40, height=40, cache_width=80)
            picture.fit = ft.BoxFit.CONTAIN
            picture.error_content = ft.Icon(ft.Icons.BROKEN_IMAGE_OUTLINED)
            return ft.TextButton(ft.Row([picture, text]), on_click=lambda e: choose(src))

        async def add(e: ft.Event) -> None:
            files = await ft.FilePicker().pick_files(
                dialog_title=TEXT["choose_image"],
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=list(IMAGE_TYPES),
            )
            if not files:
                return
            try:
                choose(add_image(root, Path(files[0].path)))
            except FileOpError as exc:
                error.value = str(exc)
                error.update()

        lines = [line(src) for src in list_images(root)]
        images = ft.ListView(lines or [ft.Text(TEXT["no_images"], size=13)], expand=True)
        button = ft.OutlinedButton(TEXT["add_image"], icon=ft.Icons.ADD, on_click=add)
        stretch = ft.CrossAxisAlignment.STRETCH
        controls = [images, error, ft.Row([button])]
        return ft.Column(controls, width=360, height=380, horizontal_alignment=stretch)

    return await _choose(page, TEXT["choose_image"], content, TEXT["remove_image"])


async def pick_date(page: ft.Page, current: str | None) -> str | None:
    """A date as the form's file has it, chosen in a calendar; None if cancelled."""
    chosen: asyncio.Future[str | None] = asyncio.get_running_loop().create_future()
    picker = calendar(date.fromisoformat(current) if current else None, None, None)
    picker.on_change = lambda e: chosen.set_result(chosen_date(picker).isoformat())
    picker.on_dismiss = lambda e: chosen.set_result(None)
    page.show_dialog(picker)
    return await chosen


_OPTIONS: PropSpec = get_spec("Select").prop("options")


async def pick_mask(page: ft.Page, current: str | None) -> str | None:
    def content(choose: Callable[[str], None]) -> ft.Control:
        def line(label: str, mask: str) -> ft.Control:
            weight = ft.FontWeight.BOLD if mask == current else None
            shown = mask.replace("|", TEXT["mask_or"])
            texts = [
                ft.Text(label, size=13, color=ft.Colors.ON_SURFACE, weight=weight),
                ft.Text(shown, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            ]
            return ft.TextButton(
                ft.Row([ft.Column(texts, spacing=0, tight=True)]), on_click=lambda e: choose(mask)
            )

        return ft.Column([line(*mask) for mask in MASKS], width=360, tight=True, spacing=0)

    return await _choose(page, TEXT["choose_mask"], content, TEXT["no_mask"])


def _icon_names() -> list[str]:
    """One of each: the other ones are the same icon with another drawing."""
    names = (icon.name.lower() for icon in ft.Icons)
    return [n for n in names if not n.endswith(("_outlined", "_rounded", "_sharp"))]


async def pick_icon(page: ft.Page, current: str | None) -> str | None:
    names = _icon_names()

    def content(choose: Callable[[str], None]) -> ft.Control:
        found = ft.GridView(expand=True, max_extent=44, spacing=2, run_spacing=2)
        nothing = ft.Text(TEXT["no_icons"], size=13, visible=False)

        def button(name: str) -> ft.Control:
            return ft.IconButton(
                getattr(ft.Icons, name.upper()),
                tooltip=name,
                icon_color=ft.Colors.PRIMARY if name == current else None,
                on_click=lambda e: choose(name),
            )

        def show(e: ft.Event | None) -> None:
            wanted = (search.value or "").strip().lower().replace(" ", "_")
            # The ones that start with the text come first.
            some = sorted((n for n in names if wanted in n), key=lambda n: not n.startswith(wanted))
            some = some[:_ICONS_SHOWN] if wanted else list(COMMON_ICONS)
            found.controls = [button(name) for name in some]
            nothing.visible = not some
            if e is not None:
                column.update()

        search = ft.TextField(
            hint_text=TEXT["search_icons"],
            prefix_icon=ft.Icons.SEARCH,
            dense=True,
            text_size=13,
            autofocus=True,
            on_change=show,
        )
        stretch = ft.CrossAxisAlignment.STRETCH
        column = ft.Column([search, nothing, found], width=420, height=380)
        column.horizontal_alignment = stretch
        show(None)
        return column

    return await _choose(page, TEXT["pick_icon"], content, TEXT["no_icon"])


_SHORTCUT: PropSpec = get_spec("MenuItem").prop("shortcut")


async def pick_shortcut(page: ft.Page, current: str | None) -> str | None:
    """The keys that the user presses. Meanwhile the ones of the Studio do nothing."""
    before, chosen = page.on_keyboard_event, current or ""
    shown = ft.Text(chosen or TEXT["press_keys"], size=16)
    error = ft.Text(size=12, color=ft.Colors.ERROR)
    column = ft.Column([shown, error], width=360, tight=True)

    def on_key(e: ft.KeyboardEvent) -> None:
        nonlocal chosen
        held = e.key.split(" ")[0] in ("Control", "Shift", "Alt", "Meta")
        if held or not (e.ctrl or e.alt) and e.key in ("Tab", "Enter", "Escape", " "):
            return
        text = shortcut_text(e.key, e.ctrl, e.alt, e.shift)
        error.value = check_value(_SHORTCUT, text) or ""
        if not error.value:
            chosen = text
        shown.value = text
        column.update()

    page.on_keyboard_event = on_key
    try:
        return await _choose(
            page,
            TEXT["choose_shortcut"],
            lambda choose: column,
            accept=lambda close: None if error.value else close(chosen),
        )
    finally:
        page.on_keyboard_event = before


async def pick_options(
    page: ft.Page, current: Sequence[str] | None, series: bool = False
) -> list[str] | None:
    """The list, written with one option, or one series of a Chart, on each line."""
    field = ft.TextField(
        value="\n".join(current or ()),
        helper=TEXT["one_series_per_line" if series else "one_per_line"],
        multiline=True,
        min_lines=8,
        max_lines=12,
        text_size=13,
        width=360,
        autofocus=True,
    )

    def accept(choose: Callable[[list[str]], None]) -> None:
        options = ops.parse_options(field.value, commas=not series)
        field.error = check_value(_OPTIONS, options)
        if field.error:
            field.update()
        else:
            choose(options)

    title = TEXT["edit_series" if series else "edit_options"]
    return await _choose(page, title, lambda choose: field, accept=accept)


_COLUMNS: PropSpec = get_spec("Table").prop("columns")


async def pick_columns(
    page: ft.Page, current: Sequence[Mapping[str, object]] | None
) -> list[dict[str, object]] | None:
    """The columns of a Table, one on each line."""
    lines = ft.Column(spacing=8, scroll=ft.ScrollMode.AUTO, expand=True)
    error = ft.Text(size=12, color=ft.Colors.ERROR)

    def update(control: ft.Control = lines) -> None:
        try:
            control.update()
        except RuntimeError:  # the dialog is not open yet
            pass

    def button(icon: ft.Icons, tooltip: str, action: Callable[[], None]) -> ft.IconButton:
        def on_click(e: ft.Event) -> None:
            action()
            update()

        return ft.IconButton(icon, icon_size=16, tooltip=TEXT[tooltip], on_click=on_click)

    def add(column: Mapping[str, object]) -> None:
        def field(name: str, **kwargs: object) -> ft.TextField:
            value = "" if column.get(name) is None else str(column[name])
            label = TEXT[f"column_{name}"]
            return ft.TextField(value, label=label, dense=True, text_size=13, **kwargs)

        def move(step: int) -> None:
            index = lines.controls.index(line)
            lines.controls.remove(line)
            lines.controls.insert(max(index + step, 0), line)

        def on_submit(e: ft.Event) -> None:
            add({})
            update()

        def menu(name: str, choices: Sequence[str], **kwargs: object) -> ft.Dropdown:
            return ft.Dropdown(
                label=TEXT[f"column_{name}"],
                value=column.get(name) or choices[0],
                options=[ft.DropdownOption(key=choice, text=choice) for choice in choices],
                dense=True,
                text_size=13,
                width=110,
                height=36,
                content_padding=ft.Padding.symmetric(horizontal=8, vertical=10),
                **kwargs,
            )

        def on_format(e: ft.Event) -> None:
            decimals.disabled = kind.value != "number"
            if not decimals.disabled:
                align.value = "end"
            elif align.value == "end":
                align.value = TEXT_ALIGN[0]
            update()

        title = field("title", expand=True, autofocus=True, on_submit=on_submit)
        align = menu("align", TEXT_ALIGN)
        kind = menu("format", COLUMN_FORMATS, on_select=on_format)
        decimals = field("decimals", width=104, hint_text="2", disabled=kind.value != "number")
        line = ft.Row(
            [
                title,
                field("width", width=80),
                align,
                kind,
                decimals,
                button(ft.Icons.ARROW_UPWARD, "move_up", lambda: move(-1)),
                button(ft.Icons.ARROW_DOWNWARD, "move_down", lambda: move(1)),
                button(ft.Icons.DELETE_OUTLINE, "delete", lambda: lines.controls.remove(line)),
            ],
            spacing=4,
        )
        lines.controls.append(line)

    def accept(choose: Callable[[list[dict[str, object]]], None]) -> None:
        columns = []
        error.value = None
        for line in lines.controls:
            values = (control.value.strip() for control in line.controls[:5])
            title, width, align, kind, decimals = values
            if kind != "number":
                decimals = ""
            wrong = next((text for text in (width, decimals) if text and not text.isdecimal()), "")
            if wrong:
                error.value = TEXT["column_number_error"].format(text=wrong)
                break
            if title or width:
                columns.append({"title": title})
                if width:
                    columns[-1]["width"] = int(width)
                if align != TEXT_ALIGN[0]:
                    columns[-1]["align"] = align
                if kind != COLUMN_FORMATS[0]:
                    columns[-1]["format"] = kind
                if decimals:
                    columns[-1]["decimals"] = int(decimals)
        error.value = error.value or check_value(_COLUMNS, columns)
        if error.value:
            update(error)
        else:
            choose(columns)

    def content(choose: Callable) -> ft.Control:
        plus = button(ft.Icons.ADD, "add_column", lambda: add({}))
        note = ft.Text(TEXT["column_width_help"], size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        controls = [lines, error, ft.Row([plus, note], spacing=4)]
        return ft.Column(controls, width=740, height=340)

    for column in current or ({},):
        add(column)
    return await _choose(page, TEXT["edit_columns"], content, accept=accept)
