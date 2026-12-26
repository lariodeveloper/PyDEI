"""Component registry: data-only descriptions of the components PyDEI knows."""

from dataclasses import dataclass

MAIN_AXIS = ("start", "center", "end", "space_between", "space_around", "space_evenly")
CROSS_AXIS = ("start", "center", "end", "stretch")
IMAGE_FIT = ("contain", "cover", "fill", "none")
TEXT_ALIGN = ("start", "center", "end")
SIDES = ("left", "top", "right", "bottom")
# Theme colors: unlike a fixed one, they follow the light and the dark theme.
COLOR_ROLES = (
    "primary",
    "on_primary",
    "primary_container",
    "on_primary_container",
    "secondary",
    "on_secondary",
    "secondary_container",
    "on_secondary_container",
    "tertiary",
    "on_tertiary",
    "tertiary_container",
    "on_tertiary_container",
    "error",
    "on_error",
    "error_container",
    "on_error_container",
    "surface",
    "on_surface",
    "on_surface_variant",
    "surface_container_low",
    "surface_container",
    "surface_container_high",
    "outline",
    "outline_variant",
)
# The groups of the Object Inspector, in order.
PROP_CATEGORIES = (
    "General",
    "Layout",
    "Appearance",
    "Typography",
    "Behavior",
    "Accessibility",
)


class Color:
    """Property type: "#RRGGBB" or one of COLOR_ROLES."""


class Spacing:
    """Property type: an int for the four sides, or a dict with some of SIDES."""


class Options:
    """Property type: a list of different texts, one line each."""


@dataclass(frozen=True)
class PropSpec:
    """A property whose default is None is automatic until it gets a value."""

    name: str
    type: type
    default: object
    choices: tuple[str, ...] | None = None
    category: str = "General"
    minimum: int | None = None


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
_AUTOFOCUS = PropSpec("autofocus", bool, False, category="Behavior")
_TOOLTIP = PropSpec("tooltip", str, "")
_BGCOLOR = PropSpec("bgcolor", Color, None, category="Appearance")
_TEXT_ALIGN = PropSpec("text_align", str, "start", TEXT_ALIGN, category="Typography")
_LABEL_SIZE = PropSpec("size", int, 14, category="Typography")
_AUTO_SIZE = PropSpec("size", int, None, category="Typography", minimum=1)
_MIN_SIZE = tuple(
    PropSpec(name, int, None, category="Layout", minimum=0) for name in ("min_width", "min_height")
)


def _box(inner: int | None) -> tuple[PropSpec, ...]:
    """What every component has. `inner`: the default padding and radius (None: Material's)."""
    return (
        _EXPAND,
        PropSpec("width", int, None, category="Layout", minimum=0),
        PropSpec("height", int, None, category="Layout", minimum=0),
        *_MIN_SIZE,
        PropSpec("max_width", int, None, category="Layout", minimum=0),
        PropSpec("max_height", int, None, category="Layout", minimum=0),
        PropSpec("margin", Spacing, 0, category="Layout"),
        PropSpec("padding", Spacing, inner, category="Layout"),
        _BGCOLOR,
        PropSpec("border_radius", int, inner, category="Appearance", minimum=0),
        PropSpec("visible", bool, True, category="Behavior"),
    )


def _text(size: PropSpec) -> tuple[PropSpec, ...]:
    """What every component with a text has."""
    return (
        PropSpec("color", Color, None, category="Appearance"),
        PropSpec("font_family", str, "", category="Typography"),
        size,
        PropSpec("bold", bool, False, category="Typography"),
        PropSpec("italic", bool, False, category="Typography"),
        PropSpec("semantics_label", str, "", category="Accessibility"),
    )


_LABEL = PropSpec("label", str, "")
_HINT = PropSpec("hint", str, "")
_READ_ONLY = PropSpec("read_only", bool, False, category="Behavior")
_MAX_LENGTH = PropSpec("max_length", int, None, category="Behavior", minimum=1)


_SPECS = (
    ComponentSpec(
        "Form",
        "Containers",
        True,
        (
            PropSpec("title", str, ""),
            PropSpec("width", int, 800, category="Layout"),
            PropSpec("height", int, 600, category="Layout"),
            *_MIN_SIZE,
            _BGCOLOR,
            PropSpec("resizable", bool, True, category="Behavior"),
            PropSpec("maximized", bool, False, category="Behavior"),
        ),
        ("on_load",),
    ),
    ComponentSpec(
        "Column",
        "Layouts",
        True,
        (
            _TOOLTIP,
            PropSpec("spacing", int, 10, category="Layout"),
            PropSpec("alignment", str, "start", MAIN_AXIS, category="Layout"),
            PropSpec("horizontal_alignment", str, "start", CROSS_AXIS, category="Layout"),
            *_box(0),
            _DISABLED,
            PropSpec("scroll", bool, False, category="Behavior"),
        ),
        (),
    ),
    ComponentSpec(
        "Row",
        "Layouts",
        True,
        (
            _TOOLTIP,
            PropSpec("spacing", int, 10, category="Layout"),
            PropSpec("alignment", str, "start", MAIN_AXIS, category="Layout"),
            PropSpec("vertical_alignment", str, "center", CROSS_AXIS, category="Layout"),
            PropSpec("wrap", bool, False, category="Layout"),
            *_box(0),
            _DISABLED,
        ),
        (),
    ),
    ComponentSpec(
        "Label",
        "Basic Controls",
        False,
        (
            PropSpec("value", str, "Label"),
            _TOOLTIP,
            *_text(_LABEL_SIZE),
            _TEXT_ALIGN,
            PropSpec("max_lines", int, None, category="Typography", minimum=1),
            *_box(0),
        ),
        (),
    ),
    ComponentSpec(
        "Button",
        "Basic Controls",
        False,
        (
            PropSpec("text", str, "Button"),
            _TOOLTIP,
            *_text(_AUTO_SIZE),
            *_box(None),
            _DISABLED,
            _AUTOFOCUS,
        ),
        ("on_click",),
    ),
    ComponentSpec(
        "TextField",
        "Basic Controls",
        False,
        (
            PropSpec("value", str, ""),
            _LABEL,
            _HINT,
            _TOOLTIP,
            *_text(_AUTO_SIZE),
            _TEXT_ALIGN,
            *_box(None),
            PropSpec("password", bool, False, category="Behavior"),
            _READ_ONLY,
            _MAX_LENGTH,
            _DISABLED,
            _AUTOFOCUS,
        ),
        ("on_change", "on_submit"),
    ),
    ComponentSpec(
        "TextArea",
        "Basic Controls",
        False,
        (
            PropSpec("value", str, ""),
            _LABEL,
            _HINT,
            _TOOLTIP,
            *_text(_AUTO_SIZE),
            _TEXT_ALIGN,
            PropSpec("lines", int, 3, category="Layout", minimum=1),
            *_box(None),
            _READ_ONLY,
            _MAX_LENGTH,
            _DISABLED,
            _AUTOFOCUS,
        ),
        ("on_change",),
    ),
    ComponentSpec(
        "CheckBox",
        "Basic Controls",
        False,
        (
            PropSpec("value", bool, False),
            PropSpec("label", str, "CheckBox"),
            _TOOLTIP,
            *_text(_AUTO_SIZE),
            *_box(0),
            _DISABLED,
            _AUTOFOCUS,
        ),
        ("on_change",),
    ),
    ComponentSpec(
        "Select",
        "Basic Controls",
        False,
        (
            PropSpec("options", Options, ()),
            PropSpec("value", str, None),
            _LABEL,
            _HINT,
            _TOOLTIP,
            *_text(_AUTO_SIZE),
            *_box(None),
            _DISABLED,
            _AUTOFOCUS,
        ),
        ("on_change",),
    ),
    ComponentSpec(
        "Image",
        "Basic Controls",
        False,
        (
            PropSpec("src", str, ""),
            _TOOLTIP,
            PropSpec("semantics_label", str, "", category="Accessibility"),
            PropSpec("fit", str, "contain", IMAGE_FIT, category="Appearance"),
            *_box(0),
        ),
        (),
    ),
)

REGISTRY: dict[str, ComponentSpec] = {s.type: s for s in _SPECS}


def get_spec(type_name: str) -> ComponentSpec | None:
    return REGISTRY.get(type_name)
