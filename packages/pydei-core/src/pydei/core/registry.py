"""Component registry: data-only descriptions of the components PyDEI knows."""

from dataclasses import dataclass

MAIN_AXIS = ("start", "center", "end", "space_between", "space_around", "space_evenly")
CROSS_AXIS = ("start", "center", "end", "stretch")


@dataclass(frozen=True)
class PropSpec:
    name: str
    type: type
    default: object
    choices: tuple[str, ...] | None = None


@dataclass(frozen=True)
class ComponentSpec:
    type: str
    category: str
    is_container: bool
    props: tuple[PropSpec, ...]
    events: tuple[str, ...]

    def prop(self, name: str) -> PropSpec | None:
        return next((p for p in self.props if p.name == name), None)


_EXPAND = PropSpec("expand", bool, False)
_DISABLED = PropSpec("disabled", bool, False)

_SPECS = (
    ComponentSpec(
        "Form",
        "Containers",
        True,
        (PropSpec("title", str, ""), PropSpec("width", int, 800), PropSpec("height", int, 600)),
        ("on_load",),
    ),
    ComponentSpec(
        "Column",
        "Layouts",
        True,
        (
            PropSpec("spacing", int, 10),
            PropSpec("alignment", str, "start", MAIN_AXIS),
            PropSpec("horizontal_alignment", str, "start", CROSS_AXIS),
            _EXPAND,
            PropSpec("scroll", bool, False),
        ),
        (),
    ),
    ComponentSpec(
        "Row",
        "Layouts",
        True,
        (
            PropSpec("spacing", int, 10),
            PropSpec("alignment", str, "start", MAIN_AXIS),
            PropSpec("vertical_alignment", str, "center", CROSS_AXIS),
            _EXPAND,
            PropSpec("wrap", bool, False),
        ),
        (),
    ),
    ComponentSpec(
        "Label",
        "Basic Controls",
        False,
        (
            PropSpec("value", str, "Label"),
            PropSpec("size", int, 14),
            PropSpec("bold", bool, False),
            _EXPAND,
        ),
        (),
    ),
    ComponentSpec(
        "Button",
        "Basic Controls",
        False,
        (PropSpec("text", str, "Button"), _DISABLED, _EXPAND),
        ("on_click",),
    ),
    ComponentSpec(
        "TextField",
        "Basic Controls",
        False,
        (
            PropSpec("value", str, ""),
            PropSpec("label", str, ""),
            PropSpec("hint", str, ""),
            PropSpec("password", bool, False),
            _DISABLED,
            _EXPAND,
        ),
        ("on_change", "on_submit"),
    ),
)

REGISTRY: dict[str, ComponentSpec] = {s.type: s for s in _SPECS}


def get_spec(type_name: str) -> ComponentSpec | None:
    return REGISTRY.get(type_name)
