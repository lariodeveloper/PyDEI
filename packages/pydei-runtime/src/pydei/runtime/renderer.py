"""Translation of form nodes into Flet controls."""

from collections.abc import Mapping
from datetime import date
from decimal import Decimal

import flet as ft

from pydei.core import COLOR_ROLES, ROOTS, SIDES, Node, node_props, spacing_sides

from . import menus
from .date_field import DateField
from .dates import region
from .mask_edit import MaskEdit
from .number_edit import NumberEdit
from .radio_field import RadioField
from .select_field import SearchField, SelectField
from .table import TableView
from .updates import request_update

EVENT_ATTRS: dict[tuple[str, str], str] = {
    ("Button", "on_click"): "on_click",
    ("MenuItem", "on_click"): "on_click",
    ("TextField", "on_change"): "on_change",
    ("TextField", "on_submit"): "on_submit",
    ("TextArea", "on_change"): "on_change",
    ("CheckBox", "on_change"): "on_change",
    ("Select", "on_change"): "on_change",
    ("RadioGroup", "on_change"): "on_change",
    ("DatePicker", "on_change"): "on_typed",
    ("NumberField", "on_change"): "on_typed",
    ("TabView", "on_change"): "on_change",
    ("Table", "on_select"): "on_select",
    ("Table", "on_open"): "on_open",
    ("Table", "on_check"): "on_check",
    **{
        (type_name, event): event
        for type_name in (
            *("TextField", "TextArea", "CheckBox", "Select", "DatePicker", "NumberField"),
        )
        for event in ("on_focus", "on_blur")
    },
}


def show_tab(tabs: ft.Tabs, index: int) -> bool:
    """Show the page of a tab. False: it was already on screen."""
    pages = tabs.content.controls[1:]
    tabs.selected_index = index = max(min(index, len(pages) - 1), 0)
    changed = not any(page.visible for page in pages[index : index + 1])
    for i, page in enumerate(pages):
        page.visible = i == index
    return changed


def _tab_view(pages: list[ft.Control]) -> ft.Tabs:
    """Not a TabBarView: that one needs a fixed height. The box of each Tab has its header in
    `data`. Flutter needs one tab at least."""
    bar = ft.TabBar(tabs=[page.data for page in pages] or [ft.Tab(label="")])
    tabs = ft.Tabs(length=len(bar.tabs), content=ft.Column([bar, *pages], spacing=0))

    def on_change(e: ft.Event) -> bool:
        changed = show_tab(tabs, int(e.data))
        request_update(tabs)
        return changed

    tabs.on_change = on_change
    return tabs


def _fill_page(tabs: ft.Tabs, fill: bool) -> None:
    """Whether the pages take the height of the TabView, or it takes the one of its page."""
    tabs.content.tight = not fill
    for page in tabs.content.controls[1:]:
        page.expand = fill or None


def dialog_box(title: str, content: list[ft.Control]) -> ft.Container:
    """What a dialog shows, with its title."""
    heading = [ft.Text(title, size=24)] if title else []
    return ft.Container(ft.Column([*heading, *content], spacing=16, tight=True), padding=24)


def _dialog(node: Node, body: ft.Column) -> ft.Container:
    box = dialog_box(node.props.get("title", ""), [body])
    box.width, box.height = node.props.get("width", 400), node.props.get("height")
    body.tight = box.height is None
    body.expand = box.height is not None or None
    return box


@ft.control
class FlatButton(ft.Button):
    """A Button of a ToolBar."""

    def init(self) -> None:
        self.elevation = 0
        self.bgcolor = ft.Colors.TRANSPARENT
        self.height = 36


class _Body(ft.Container):
    """What is under the bars of a form."""


def _with_bars(node: Node, children: list[ft.Control]) -> tuple[ft.Column, ft.Column]:
    """The column of the components, and what has it. The bars at the start of the form, and the
    StatusBar at its end, are outside it."""
    kinds = [child.type for child in node.children if child.type != "ContextMenu"]
    count = next((i for i, kind in enumerate(kinds) if kind not in menus.BARS), len(kinds))
    end = len(children) - (kinds[-1:] == ["StatusBar"])
    column = ft.Column(children[count:end], expand=True)
    around = ft.Padding.only(top=10 if count else 0, bottom=10 if end < len(children) else 0)
    if not (around.top or around.bottom):
        return column, column
    parts = [*children[:count], _Body(column, expand=True, padding=around), *children[end:]]
    stretch = ft.CrossAxisAlignment.STRETCH
    return column, ft.Column(parts, spacing=0, expand=True, horizontal_alignment=stretch)


def page_padding(root: ft.Column, padding: int) -> int:
    """The one the page needs so that the components have `padding` around them. The bars touch
    the borders of the window."""
    body = next((part for part in root.controls if isinstance(part, _Body)), None)
    if body is None:
        return padding
    body.padding = padding
    return 0


def _chart(children: list[ft.Control]) -> ft.Control:
    try:
        from .chart import ChartView
    except ModuleNotFoundError as error:
        if error.name != "flet_charts":
            raise
        raise RuntimeError(
            "A Chart needs the flet-charts library. In PyDEI Studio, check Charts in "
            "Project > Project Settings > Libraries"
        ) from None
    return ChartView()


_FACTORIES = {
    "Dialog": lambda children: ft.Column(controls=children),
    "Column": lambda children: ft.Column(controls=children),
    "Row": lambda children: ft.Row(controls=children),
    "ToolBar": lambda children: ft.Row(controls=children),
    "StatusBar": lambda children: ft.Row(controls=children),
    "Grid": lambda children: ft.ResponsiveRow(controls=children),
    "Stack": lambda children: ft.Stack(controls=children),
    "FormView": lambda children: ft.Container(alignment=ft.Alignment.TOP_LEFT),
    "TabView": _tab_view,
    "Tab": lambda children: ft.Column(controls=children),
    "Label": lambda children: ft.Text(),
    "Button": lambda children: ft.Button(),
    "TextField": lambda children: MaskEdit(),
    "TextArea": lambda children: ft.TextField(
        multiline=True,
        text_vertical_align=ft.VerticalAlignment.START,
        align_label_with_hint=True,  # the label starts at the top too
    ),
    "CheckBox": lambda children: ft.Checkbox(),
    "Select": lambda children: SelectField(),
    "RadioGroup": lambda children: RadioField(content=ft.Column()),
    "DatePicker": lambda children: DateField(),
    "NumberField": lambda children: NumberEdit(),
    "Image": lambda children: ft.Image(src=""),
    "Table": lambda children: TableView(),
    "Chart": _chart,
    "ProgressBar": lambda children: ft.ProgressBar(bar_height=6),
}
# A box with a label, drawn alike.
_FIELDS = ("TextField", "TextArea", "Select", "DatePicker", "NumberField")
_LIMITS = {"min_date": "low", "min_value": "low", "max_date": "high", "max_value": "high"}

_TYPED = {"DatePicker": date.fromisoformat, "NumberField": Decimal}  # from the text in the file

_RENAMED = {
    (kind, name): flet_name
    for kind in _FIELDS
    for name, flet_name in (
        ("hint", "hint_text"),
        ("padding", "content_padding"),
        ("size", "text_size"),
    )
}
# Set on the box around every component...
_BOX = frozenset(
    {"width", "height", "min_width", "min_height", "max_width", "max_height"}
    | {"margin", "expand", "visible", "tooltip", "col", *SIDES}
)
# ...and, where Material has no equivalent, these too.
_BOX_LOOK = frozenset({"bgcolor", "padding", "border_radius"})
_LAYOUTS = ("Column", "Row", "Grid", "Stack", "FormView", "TabView", "Tab")
_LAYOUTS += ("ToolBar", "StatusBar")
_LOOK_IN_BOX = (*_LAYOUTS, "Label", "CheckBox", "RadioGroup", "Image", "Table", "Chart")
_TEXT_STYLE = frozenset({"font_family", "bold", "italic"})
_BUTTON_STYLE = _TEXT_STYLE | {"size", "padding", "border_radius"}
_BUTTON_CONTENT = ("text", "icon", "semantics_label")
_RADIO_LOOK = _TEXT_STYLE | {"options", "label", "horizontal", "size", "color", "autofocus"}
_CHECK_LABEL = _TEXT_STYLE | {"label", "size", "color", "semantics_label", "disabled"}


def flet_color(value: str | None) -> str | None:
    return ft.Colors[value.upper()] if value in COLOR_ROLES else value


def _padding(value: int | dict | None) -> ft.Padding | None:
    return None if value is None else ft.Padding(*spacing_sides(value))


def _by_value(options: object) -> Mapping[object, str]:
    return options if isinstance(options, Mapping) else {text: text for text in options}


def _button_style(values: dict[str, object], flat: bool) -> ft.ButtonStyle | None:
    """None keeps Material's style. A text style replaces the whole of Material's one, so it
    repeats the values that did not change."""
    text = None
    if any(values[name] for name in _TEXT_STYLE | {"size"}):
        text = ft.TextStyle(
            size=values["size"] or 14,
            weight=ft.FontWeight.BOLD if values["bold"] else ft.FontWeight.W_500,
            letter_spacing=0.1,
            italic=values["italic"],
            font_family=values["font_family"] or None,
        )
    padding, radius = values["padding"], values["border_radius"]
    if padding is None and (flat or not values["text"]):
        padding = 8
    if flat and radius is None:
        radius = 4
    padding = _padding(padding)
    if text is None and padding is None and radius is None:
        return None
    shape = None if radius is None else ft.RoundedRectangleBorder(radius=radius)
    return ft.ButtonStyle(text_style=text, padding=padding, shape=shape)


def _button_content(control: ft.Button, values: dict[str, object]) -> None:
    text, label = values["text"], values["semantics_label"]
    icon = menus.icon(values["icon"]) if values["icon"] else None
    if text or icon is None:
        control.icon = icon
        control.content = ft.Text(text, semantics_label=label) if label else text
    else:
        control.icon, control.content = None, icon
        icon.semantics_label = label or values["tooltip"] or None


def _field_text_style(values: dict[str, object]) -> ft.TextStyle | None:
    if not any(values[name] for name in _TEXT_STYLE):
        return None
    return ft.TextStyle(
        weight=ft.FontWeight.BOLD if values["bold"] else None,
        italic=values["italic"],
        font_family=values["font_family"] or None,
    )


def _apply_check_label(control: ft.Checkbox, values: dict[str, object]) -> None:
    label = values["semantics_label"] or None
    control.semantics_label = None if values["label"] else label
    control.label = None
    color = flet_color(values["color"])
    if values["label"]:
        control.label = ft.Text(
            values["label"],
            semantics_label=label,
            size=values["size"],
            color=ft.Colors.with_opacity(0.38, color or ft.Colors.ON_SURFACE)
            if values["disabled"]
            else color,
            weight=ft.FontWeight.BOLD if values["bold"] else None,
            italic=values["italic"],
            font_family=values["font_family"] or None,
        )


def _apply_radio_look(control: RadioField, values: dict[str, object]) -> None:
    color = flet_color(values["color"])
    style = ft.TextStyle(
        size=values["size"],
        color=ft.Colors.with_opacity(0.38, color) if color and values["disabled"] else color,
        weight=ft.FontWeight.BOLD if values["bold"] else None,
        italic=values["italic"],
        font_family=values["font_family"] or None,
    )
    look = (values["label"], values["horizontal"], style, values["disabled"], values["autofocus"])
    control.set_look(*look)


def apply_prop(
    control: ft.Control, box: ft.Control, type_name: str, name: str, values: dict[str, object]
) -> ft.Control:
    """Set PyDEI property `name` on the Flet control or on its box, translating names and
    values. `values` has every property: some of them share one Flet property. Returns what to
    update: the box, with all it has inside, only when it changed too."""
    if type_name in ROOTS:
        return box  # its props go to the window (run()) or to the box of the dialog
    if type_name in menus.TYPES:
        return menus.apply(control, box, type_name, name, values)
    value = values[name]
    if name == "context_menu":
        return box  # the form opens it
    flat = isinstance(control, FlatButton)
    if type_name == "Button" and name in _BUTTON_CONTENT:
        _button_content(control, values)
        if name == "text":  # one with only an icon has another padding
            control.style = _button_style(values, flat)
        return control
    if type_name == "Button" and name in _BUTTON_STYLE:
        control.style = _button_style(values, flat)
        return control
    if type_name == "CheckBox" and name in _CHECK_LABEL:
        _apply_check_label(control, values)
        if name != "disabled":  # which the box has too
            return control
    if type_name == "RadioGroup" and name in ("semantics_label", "label"):
        box.content.label = values["semantics_label"] or values["label"] or None
    if type_name == "RadioGroup" and (name in _RADIO_LOOK or name == "disabled"):
        if name == "options":
            control.set_options(_by_value(value))
        _apply_radio_look(control, values)
        if name != "disabled":
            return box if name == "label" else control
    if type_name == "Chart" and name in ("kind", "series", "legend"):
        setattr(control, name, value)
        control.draw()
        return control
    if type_name == "Chart" and name == "semantics_label":
        control.label.label = value or None
        return control
    if type_name == "ProgressBar" and name in ("value", "max", "indeterminate"):
        part = min(values["value"] / values["max"], 1)
        control.value = None if values["indeterminate"] else part
        return control
    if type_name in _FIELDS and name in _TEXT_STYLE:
        control.text_style = _field_text_style(values)
        return control
    if type_name in _FIELDS and name == "border_radius":
        control.border = None if value is None else ft.OutlineInputBorder(border_radius=value)
        return control
    if type_name in _FIELDS and name == "semantics_label":
        box.content.content.label = value or None
        return box
    if type_name == "Button" and name in ("default", "cancel", "result", "shortcut"):
        return box  # read when a key or a click needs them
    if type_name == "Table" and name in ("columns", "multi_select", "page_size"):
        getattr(control, f"set_{name}")(value)
        return box
    if type_name == "Table" and name == "autofocus":
        control.keys.autofocus = value
        return box
    if type_name == "TextField" and name in ("value", "mask"):
        control.set_mask(values["mask"])
        if name == "value":
            control.set_text(value)
        return control
    if type_name == "NumberField" and name in ("value", "decimals", "thousands"):
        control.set_format(values["decimals"], values["thousands"])
        if name != "value":
            return control
    if type_name in _TYPED and (name == "value" or name in _LIMITS):
        found = _TYPED[type_name](value) if value else None
        if name == "value":
            control.set_typed(found)
        else:
            setattr(control, _LIMITS[name], found)
            control.settle()
        return control
    if name == "selected_index":
        show_tab(control, value)
        return box
    if type_name == "Tab" and name == "label":
        box.data.label = value
        return box
    if type_name == "Row" and name in ("wrap", "scroll"):  # one that scrolls has no width to wrap
        control.wrap = values["wrap"]
        control.scroll = ft.ScrollMode.AUTO if values["scroll"] and not values["wrap"] else None
        return control
    if name == "options":
        control.set_options(_by_value(value))
        return control
    if type_name in ("Select", "RadioGroup") and name == "value":
        control.set_choice(value)
        return control
    if (type_name, name) in (("Select", "search"), ("FormView", "form")):
        return control  # it is another control, or another form
    if type_name == "Select" and name == "size":
        value = value or 16  # as in a TextField
    elif type_name == "TextArea" and name == "height":
        control.fit_parent_size = value is not None
    elif type_name == "TabView" and name == "height":
        _fill_page(control, value is not None)
    elif name == "column_span":
        name = "col"
    elif name == "lines":
        name = "min_lines"
    elif type_name == "Image" and name == "src":
        control.visible = bool(value)  # Flet shows an error for an empty address
    elif type_name == "Table" and name == "disabled":
        control.opacity = 0.38 if value else 1
    elif type_name in ("Image", "Table") and name == "border_radius":
        control.border_radius = value  # and the box has the one of the background
    elif type_name == "Image" and name == "semantics_label":
        control.exclude_from_semantics = not value
    elif type_name == "DatePicker" and name == "hint":
        value = value or region().hint
    elif type_name == "DatePicker" and name in ("read_only", "disabled"):
        control.suffix_icon.disabled = values["read_only"] or values["disabled"]
    if name == "alignment":
        value = ft.MainAxisAlignment[value.upper()]
    elif name in ("horizontal_alignment", "vertical_alignment"):
        value = ft.CrossAxisAlignment[value.upper()]
    elif name == "text_align":
        value = ft.TextAlign[value.upper()]
    elif name == "fit":
        value = ft.BoxFit[value.upper()]
    elif name == "scroll":
        value = ft.ScrollMode.AUTO if value else None
    elif name == "expand":
        value = value or None  # Flet wraps expand=False in Expanded too, breaking Row(wrap)
    elif name == "bold":
        name, value = "weight", ft.FontWeight.BOLD if value else None
    elif name in ("bgcolor", "color"):
        value = flet_color(value)
        if name == "bgcolor" and value is None:
            if flat:
                value = ft.Colors.TRANSPARENT
            elif type_name in ("ToolBar", "StatusBar"):
                value = ft.Colors.SURFACE_CONTAINER
    elif name == "padding":
        value = None if type_name in _LOOK_IN_BOX and not value else _padding(value)
    elif name == "margin":
        value = ft.Margin(*spacing_sides(value)) if value else None
    elif name in ("font_family", "tooltip", "semantics_label", "label"):  # "" would hide the hint
        value = value or None
    elif name == "max_lines":
        control.overflow = ft.TextOverflow.ELLIPSIS if value else None
    boxed = name in _BOX or (name in _BOX_LOOK and type_name in _LOOK_IN_BOX)
    boxed = boxed or (type_name, name) == ("ProgressBar", "padding")
    if boxed and name == "border_radius":
        value = value or None  # with 0, Flet still cuts what passes the edge
    changed = box if boxed else control
    setattr(changed, _RENAMED.get((type_name, name), name), value)
    return changed


def build_control(
    node: Node,
    children: list[ft.Control],
    fill_height: bool = False,
    parent_type: str | None = None,
) -> tuple[ft.Control, ft.Control]:
    """The Flet control, and the box around it: what goes in the container. The box is always
    there, so that the user's code can set a background without moving the component.
    `fill_height`: `expand` gives it the free height of its container."""
    children = [child for child in children if not isinstance(child, menus.MenuBox)]
    if node.type == "Form":
        return _with_bars(node, children)
    if node.type in menus.TYPES:
        control, box = menus.build(node.type, children, parent_type)
        apply_props(node, control, box, parent_type)
        return control, box
    factory = _FACTORIES.get(node.type)
    if factory is None:
        control = ft.Container(
            content=ft.Text(f"<{node.type}>"), border=ft.Border.all(1, ft.Colors.GREY)
        )
        return control, control
    control = factory(children)
    if node.type == "Select" and node.props.get("search"):
        control = SearchField()
    elif node.type == "Button" and parent_type == "ToolBar":
        control = FlatButton()
    if node.type == "Dialog":
        return control, _dialog(node, control)
    content = control
    if node.type == "Select":  # the width of a TextField, unless the box has one
        content = ft.Container(control, width=300)
    elif node.type == "ProgressBar":  # in a Row, Flutter refuses one without a limit
        content = ft.Container(control, width=200)
    elif node.type == "RadioGroup":
        content = ft.Semantics(content=control)
    if node.type in _FIELDS:  # Semantics alone does not reach the screen reader
        content = ft.MergeSemantics(ft.Semantics(content=content))
    box = ft.Container(content)
    if node.type == "Tab":
        box.data = ft.Tab(label="")
    apply_props(node, control, box, parent_type)
    if node.type == "TextArea" and fill_height:
        control.fit_parent_size = True
    elif node.type == "TabView" and fill_height:
        _fill_page(control, True)
    return control, box


def apply_props(
    node: Node, control: ft.Control, box: ft.Control, parent_type: str | None = None
) -> None:
    """Set every property, with its default when the node has none."""
    props = node_props(node.type, parent_type)
    values = {p.name: node.props.get(p.name, p.default) for p in props}
    for name in values:
        apply_prop(control, box, node.type, name, values)
