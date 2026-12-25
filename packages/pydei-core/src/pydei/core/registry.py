"""Component registry: data-only descriptions of the components PyDEI knows."""

from dataclasses import dataclass

MAIN_AXIS = ("start", "center", "end", "space_between", "space_around", "space_evenly")
CROSS_AXIS = ("start", "center", "end", "stretch")
# The groups of the Object Inspector, in order.
PROP_CATEGORIES = ("General", "Layout", "Typography", "Behavior")


@dataclass(frozen=True)
class PropSpec:
    name: str
    type: type
    default: object
    choices: tuple[str, ...] | None = None
    category: str = "General"


@dataclass(frozen=True)
class ComponentSpec:
    type: str
    category: str
    is_container: bool
    props: tuple[PropSpec, ...]
    events: tuple[str, ...]

    def prop(self, name: str) -> PropSpec | None:
        return next((p for p in self.props if p.name == name), None)


_EXPAND = PropSpec("expand", bool, False, category="Layout")
_DISABLED = PropSpec("disabled", bool, False, category="Behavior")

_SPECS = (
    ComponentSpec(
        "Form",
        "Containers",
        True,
        (
            PropSpec("title", str, ""),
            PropSpec("width", int, 800, category="Layout"),
            PropSpec("height", int, 600, category="Layout"),
        ),
        ("on_load",),
    ),
    ComponentSpec(
        "Column",
        "Layouts",
        True,
        (
            PropSpec("spacing", int, 10, category="Layout"),
            PropSpec("alignment", str, "start", MAIN_AXIS, category="Layout"),
            PropSpec("horizontal_alignment", str, "start", CROSS_AXIS, category="Layout"),
            _EXPAND,
            PropSpec("scroll", bool, False, category="Behavior"),
        ),
        (),
    ),
    ComponentSpec(
        "Row",
        "Layouts",
        True,
        (
            PropSpec("spacing", int, 10, category="Layout"),
            PropSpec("alignment", str, "start", MAIN_AXIS, category="Layout"),
            PropSpec("vertical_alignment", str, "center", CROSS_AXIS, category="Layout"),
            _EXPAND,
            PropSpec("wrap", bool, False, category="Layout"),
        ),
        (),
    ),
    ComponentSpec(
        "Label",
        "Basic Controls",
        False,
        (
            PropSpec("value", str, "Label"),
            PropSpec("size", int, 14, category="Typography"),
            PropSpec("bold", bool, False, category="Typography"),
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
            PropSpec("password", bool, False, category="Behavior"),
            _DISABLED,
            _EXPAND,
        ),
        ("on_change", "on_submit"),
    ),
)

REGISTRY: dict[str, ComponentSpec] = {s.type: s for s in _SPECS}


def get_spec(type_name: str) -> ComponentSpec | None:
    return REGISTRY.get(type_name)
