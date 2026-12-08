"""Translation of form nodes into Flet controls."""

import flet as ft

from pydei.core import Node, get_spec

EVENT_ATTRS: dict[tuple[str, str], str] = {
    ("Button", "on_click"): "on_click",
    ("TextField", "on_change"): "on_change",
    ("TextField", "on_submit"): "on_submit",
}

_FACTORIES = {
    "Form": lambda children: ft.Column(controls=children, expand=True),
    "Column": lambda children: ft.Column(controls=children),
    "Row": lambda children: ft.Row(controls=children),
    "Label": lambda children: ft.Text(),
    "Button": lambda children: ft.Button(),
    "TextField": lambda children: ft.TextField(),
}

_RENAMED = {("Button", "text"): "content", ("TextField", "hint"): "hint_text"}


def apply_prop(control: ft.Control, type_name: str, name: str, value: object) -> None:
    """Set PyDEI property `name` on the Flet control, translating names and values."""
    if type_name == "Form" or get_spec(type_name) is None:
        return  # Form props go to the window (run()); unknown types have no props
    if name == "alignment":
        value = ft.MainAxisAlignment[value.upper()]
    elif name in ("horizontal_alignment", "vertical_alignment"):
        value = ft.CrossAxisAlignment[value.upper()]
    elif name == "scroll":
        value = ft.ScrollMode.AUTO if value else None
    elif name == "expand":
        value = value or None  # Flet wraps expand=False in Expanded too, breaking Row(wrap)
    elif name == "bold":
        name, value = "weight", ft.FontWeight.BOLD if value else None
    setattr(control, _RENAMED.get((type_name, name), name), value)


def build_control(node: Node, children: list[ft.Control]) -> ft.Control:
    spec = get_spec(node.type)
    factory = _FACTORIES.get(node.type)
    if spec is None or factory is None:
        return ft.Container(
            content=ft.Text(f"<{node.type}>"), border=ft.Border.all(1, ft.Colors.GREY)
        )
    control = factory(children)
    for prop in spec.props:
        apply_prop(control, node.type, prop.name, node.props.get(prop.name, prop.default))
    return control
