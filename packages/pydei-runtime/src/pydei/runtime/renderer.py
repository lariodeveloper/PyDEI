"""Translation of form nodes into Flet controls."""

import flet as ft

from pydei.core import COLOR_ROLES, Node, check_props, get_spec, spacing_sides

EVENT_ATTRS: dict[tuple[str, str], str] = {
    ("Button", "on_click"): "on_click",
    ("TextField", "on_change"): "on_change",
    ("TextField", "on_submit"): "on_submit",
    ("TextArea", "on_change"): "on_change",
    ("CheckBox", "on_change"): "on_change",
    ("Select", "on_change"): "on_change",
}

_FACTORIES = {
    "Form": lambda children: ft.Column(controls=children, expand=True),
    "Column": lambda children: ft.Column(controls=children),
    "Row": lambda children: ft.Row(controls=children),
    "Label": lambda children: ft.Text(),
    "Button": lambda children: ft.Button(),
    "TextField": lambda children: ft.TextField(),
    "TextArea": lambda children: ft.TextField(
        multiline=True,
        text_vertical_align=ft.VerticalAlignment.START,
        align_label_with_hint=True,  # the label starts at the top too
    ),
    "CheckBox": lambda children: ft.Checkbox(),
    # Not ft.Dropdown: that one shows no focus and only fills the width with `expand`.
    "Select": lambda children: ft.DropdownM2(),
    "Image": lambda children: ft.Image(src=""),
}
_FIELDS = ("TextField", "TextArea", "Select")  # a box with a label, drawn alike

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
    | {"margin", "expand", "visible", "tooltip"}
)
# ...and, where Material has no equivalent, these too.
_BOX_LOOK = frozenset({"bgcolor", "padding", "border_radius"})
_LOOK_IN_BOX = ("Column", "Row", "Label", "CheckBox", "Image")
_TEXT_STYLE = frozenset({"font_family", "bold", "italic"})
_BUTTON_STYLE = _TEXT_STYLE | {"size", "padding", "border_radius"}
_CHECK_LABEL = _TEXT_STYLE | {"label", "size", "color", "semantics_label"}


def flet_color(value: str | None) -> str | None:
    return ft.Colors[value.upper()] if value in COLOR_ROLES else value


def _padding(value: int | dict | None) -> ft.Padding | None:
    return None if value is None else ft.Padding(*spacing_sides(value))


def _button_style(values: dict[str, object]) -> ft.ButtonStyle | None:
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
    padding, radius = _padding(values["padding"]), values["border_radius"]
    if text is None and padding is None and radius is None:
        return None
    shape = None if radius is None else ft.RoundedRectangleBorder(radius=radius)
    return ft.ButtonStyle(text_style=text, padding=padding, shape=shape)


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
    if values["label"]:
        control.label = ft.Text(
            values["label"],
            semantics_label=label,
            size=values["size"],
            color=flet_color(values["color"]),
            weight=ft.FontWeight.BOLD if values["bold"] else None,
            italic=values["italic"],
            font_family=values["font_family"] or None,
        )


def apply_prop(
    control: ft.Control, box: ft.Control, type_name: str, name: str, values: dict[str, object]
) -> None:
    """Set PyDEI property `name` on the Flet control or on its box, translating names and
    values. `values` has every property: some of them share one Flet property."""
    if type_name == "Form" or get_spec(type_name) is None:
        return  # Form props go to the window (run()); unknown types have no props
    value = values[name]
    if type_name == "Button" and name in _BUTTON_STYLE:
        control.style = _button_style(values)
        return
    if type_name == "Button" and name in ("text", "semantics_label"):
        text, label = values["text"], values["semantics_label"]
        control.content = ft.Text(text, semantics_label=label) if label else text
        return
    if type_name == "CheckBox" and name in _CHECK_LABEL:
        _apply_check_label(control, values)
        return
    if type_name in _FIELDS and name in _TEXT_STYLE:
        control.text_style = _field_text_style(values)
        return
    if type_name in _FIELDS and name == "border_radius":
        control.border = None if value is None else ft.OutlineInputBorder(border_radius=value)
        return
    if type_name in _FIELDS and name == "semantics_label":
        box.content.content.label = value or None
        return
    if name == "options":
        control.options = [ft.dropdownm2.Option(option) for option in value]
        if control.value not in value:
            control.value = None
        return
    if type_name == "Select" and name == "value" and check_props(type_name, values):
        value = None  # the file has one that is not an option
    elif type_name == "Select" and name == "size":
        value = value or 16  # as in a TextField
    elif type_name == "TextArea" and name == "height":
        control.fit_parent_size = value is not None
    elif name == "lines":
        name = "min_lines"
    elif type_name == "Image" and name == "src":
        control.visible = bool(value)  # Flet shows an error for an empty address
    elif type_name == "Image" and name == "border_radius":
        control.border_radius = value  # and the box has the one of the background
    elif type_name == "Image" and name == "semantics_label":
        control.exclude_from_semantics = not value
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
    elif name == "padding":
        value = _padding(value)
    elif name == "margin":
        value = ft.Margin(*spacing_sides(value))
    elif name in ("font_family", "tooltip", "semantics_label"):
        value = value or None
    elif name == "max_lines":
        control.overflow = ft.TextOverflow.ELLIPSIS if value else None
    boxed = name in _BOX or (name in _BOX_LOOK and type_name in _LOOK_IN_BOX)
    if boxed and name == "border_radius":
        value = value or None  # with 0, Flet still cuts what passes the edge
    setattr(box if boxed else control, _RENAMED.get((type_name, name), name), value)


def build_control(
    node: Node, children: list[ft.Control], fill_height: bool = False
) -> tuple[ft.Control, ft.Control]:
    """The Flet control, and the box around it: what goes in the container. The box is always
    there, so that the user's code can set a background without moving the component.
    `fill_height`: `expand` gives it the free height of its container."""
    spec = get_spec(node.type)
    factory = _FACTORIES.get(node.type)
    if spec is None or factory is None:
        control = ft.Container(
            content=ft.Text(f"<{node.type}>"), border=ft.Border.all(1, ft.Colors.GREY)
        )
        return control, control
    control = factory(children)
    if node.type == "Form":
        return control, control
    content = control
    if node.type == "Select":  # the width of a TextField, unless the box has one
        content = ft.Container(control, width=300)
    if node.type in _FIELDS:  # Semantics alone does not reach the screen reader
        content = ft.MergeSemantics(ft.Semantics(content=content))
    box = ft.Container(content)
    values = {p.name: node.props.get(p.name, p.default) for p in spec.props}
    for name in values:
        apply_prop(control, box, node.type, name, values)
    if node.type == "TextArea" and fill_height:
        control.fit_parent_size = True
    return control, box
