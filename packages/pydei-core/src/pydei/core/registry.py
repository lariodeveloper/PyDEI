"""Component registry: data-only descriptions of the components PyDEI knows."""

from dataclasses import dataclass, replace

MAIN_AXIS = ("start", "center", "end", "space_between", "space_around", "space_evenly")
CROSS_AXIS = ("start", "center", "end", "stretch")
IMAGE_FIT = ("contain", "cover", "fill", "none")
TEXT_ALIGN = ("start", "center", "end")
SIDES = ("left", "top", "right", "bottom")
COLUMN_FIELDS = ("title", "width", "align", "format", "decimals")
COLUMN_FORMATS = ("text", "number", "date")
ROOTS = ("Form", "Dialog")  # what a .pydeiform holds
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
# In a Mask: a digit, a letter, and one or the other.
MASK_SLOTS = "0LA"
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


class Date:
    """Property type: a text such as "2026-12-31". In the user's code it is a datetime.date."""


class Mask:
    """Property type: a text such as "000.000.000-00|AA.AAA.AAA/AAAA-00". Each of MASK_SLOTS is
    what the user types, | separates masks, and the rest is punctuation."""


class Number:
    """Property type: a text such as "1234.50", which loses no digit. In the user's code it is a
    decimal.Decimal."""


class FormName:
    """Property type: the name of a form in the same folder, without .pydeiform, or ""."""


class Shortcut:
    """Property type: the keys of a command, such as "Ctrl+N" or "F2"."""


class IconName:
    """Property type: the name of a Material icon, such as "add_circle", or ""."""


class MenuName:
    """Property type: the name of a ContextMenu of the form, or ""."""


class Options:
    """Property type: a list of different texts, one line each."""


class Columns:
    """Property type: a list of dicts with a "title" and maybe the other COLUMN_FIELDS."""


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
    child_props: tuple[PropSpec, ...] = ()  # what each component in it has besides its own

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


_VISIBLE = PropSpec("visible", bool, True, category="Behavior")
_ICON = PropSpec("icon", IconName, "")
_SHORTCUT = PropSpec("shortcut", Shortcut, "", category="Behavior")
_CONTEXT_MENU = PropSpec("context_menu", MenuName, "", category="Behavior")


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
        _VISIBLE,
    )


_SPACING = PropSpec("spacing", int, 10, category="Layout")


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


_SCROLL = PropSpec("scroll", bool, False, category="Behavior")
_STACK_SIZE = {"width": 300, "height": 200}
_TABLE_SIZE = {"height": 240}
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
        ("on_load", "on_show", "on_close"),
    ),
    ComponentSpec(
        "Dialog",
        "Containers",
        True,
        (
            PropSpec("title", str, ""),
            PropSpec("width", int, 400, category="Layout", minimum=280),
            PropSpec("height", int, None, category="Layout", minimum=0),
            _BGCOLOR,
            PropSpec("border_radius", int, 28, category="Appearance", minimum=0),  # Material's
        ),
        ("on_load",),
    ),
    ComponentSpec(
        "Column",
        "Layouts",
        True,
        (
            _TOOLTIP,
            _SPACING,
            PropSpec("alignment", str, "start", MAIN_AXIS, category="Layout"),
            PropSpec("horizontal_alignment", str, "start", CROSS_AXIS, category="Layout"),
            *_box(0),
            _DISABLED,
            _SCROLL,
            _CONTEXT_MENU,
        ),
        (),
    ),
    ComponentSpec(
        "Row",
        "Layouts",
        True,
        (
            _TOOLTIP,
            _SPACING,
            PropSpec("alignment", str, "start", MAIN_AXIS, category="Layout"),
            PropSpec("vertical_alignment", str, "center", CROSS_AXIS, category="Layout"),
            PropSpec("wrap", bool, False, category="Layout"),
            *_box(0),
            _DISABLED,
            _SCROLL,
            _CONTEXT_MENU,
        ),
        (),
    ),
    ComponentSpec(
        "Grid",
        "Layouts",
        True,
        (
            _TOOLTIP,
            PropSpec("columns", int, 2, category="Layout", minimum=1),
            _SPACING,
            PropSpec("run_spacing", int, 10, category="Layout"),
            *_box(0),
            _DISABLED,
            _CONTEXT_MENU,
        ),
        (),
        (PropSpec("column_span", int, 1, category="Layout", minimum=1),),
    ),
    ComponentSpec(
        "Stack",
        "Layouts",
        True,
        (
            _TOOLTIP,
            # With no size, Flutter makes it infinite when all its children have a position.
            *(replace(p, default=_STACK_SIZE.get(p.name, p.default)) for p in _box(0)),
            _DISABLED,
            _CONTEXT_MENU,
        ),
        (),
        tuple(PropSpec(side, int, None, category="Layout", minimum=0) for side in SIDES),
    ),
    ComponentSpec(
        "FormView",
        "Layouts",
        False,
        (PropSpec("form", FormName, ""), _TOOLTIP, *_box(0), _DISABLED, _CONTEXT_MENU),
        (),
    ),
    ComponentSpec(
        "TabView",
        "Layouts",
        True,
        (
            PropSpec("selected_index", int, 0, minimum=0),
            _TOOLTIP,
            *_box(0),
            _DISABLED,
            _CONTEXT_MENU,
        ),
        ("on_change",),
    ),
    ComponentSpec(
        "Tab",
        "Layouts",
        True,
        (
            PropSpec("label", str, "Tab"),
            _SPACING,
            PropSpec("alignment", str, "start", MAIN_AXIS, category="Layout"),
            PropSpec("horizontal_alignment", str, "start", CROSS_AXIS, category="Layout"),
            PropSpec("padding", Spacing, 10, category="Layout"),
            _BGCOLOR,
            _DISABLED,
            _SCROLL,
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
            _CONTEXT_MENU,
        ),
        (),
    ),
    ComponentSpec(
        "Button",
        "Basic Controls",
        False,
        (
            PropSpec("text", str, "Button"),
            _ICON,
            _TOOLTIP,
            *_text(_AUTO_SIZE),
            *_box(None),
            _DISABLED,
            _AUTOFOCUS,
            PropSpec("default", bool, False, category="Behavior"),
            PropSpec("cancel", bool, False, category="Behavior"),
            PropSpec("result", str, "", category="Behavior"),
            _SHORTCUT,
            _CONTEXT_MENU,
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
            PropSpec("mask", Mask, "", category="Behavior"),
            PropSpec("password", bool, False, category="Behavior"),
            _READ_ONLY,
            _MAX_LENGTH,
            _DISABLED,
            _AUTOFOCUS,
        ),
        ("on_change", "on_submit", "on_focus", "on_blur"),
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
        ("on_change", "on_focus", "on_blur"),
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
        ("on_change", "on_focus", "on_blur"),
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
            PropSpec("search", bool, False, category="Behavior"),
            _DISABLED,
            _AUTOFOCUS,
        ),
        ("on_change", "on_focus", "on_blur"),
    ),
    ComponentSpec(
        "RadioGroup",
        "Basic Controls",
        False,
        (
            PropSpec("options", Options, ()),
            PropSpec("value", str, None),
            _LABEL,
            PropSpec("horizontal", bool, False, category="Layout"),
            _TOOLTIP,
            *_text(_AUTO_SIZE),
            *_box(0),
            _DISABLED,
            _AUTOFOCUS,
        ),
        ("on_change",),
    ),
    ComponentSpec(
        "DatePicker",
        "Basic Controls",
        False,
        (
            PropSpec("value", Date, None),
            _LABEL,
            _HINT,
            _TOOLTIP,
            *_text(_AUTO_SIZE),
            *_box(None),
            PropSpec("min_date", Date, None, category="Behavior"),
            PropSpec("max_date", Date, None, category="Behavior"),
            _READ_ONLY,
            _DISABLED,
            _AUTOFOCUS,
        ),
        ("on_change", "on_focus", "on_blur"),
    ),
    ComponentSpec(
        "NumberField",
        "Basic Controls",
        False,
        (
            PropSpec("value", Number, None),
            _LABEL,
            _HINT,
            PropSpec("prefix", str, ""),
            PropSpec("suffix", str, ""),
            _TOOLTIP,
            *_text(_AUTO_SIZE),
            replace(_TEXT_ALIGN, default="end"),
            *_box(None),
            PropSpec("decimals", int, 2, category="Behavior", minimum=0),
            PropSpec("thousands", bool, True, category="Behavior"),
            PropSpec("min_value", Number, None, category="Behavior"),
            PropSpec("max_value", Number, None, category="Behavior"),
            _READ_ONLY,
            _DISABLED,
            _AUTOFOCUS,
        ),
        ("on_change", "on_focus", "on_blur"),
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
            _CONTEXT_MENU,
        ),
        (),
    ),
    ComponentSpec(
        "Table",
        "Data Display",
        False,
        (
            PropSpec("columns", Columns, ()),
            _TOOLTIP,
            # Its rows scroll, so it needs a height.
            *(replace(p, default=_TABLE_SIZE.get(p.name, p.default)) for p in _box(0)),
            _DISABLED,
            _AUTOFOCUS,
            PropSpec("multi_select", bool, False, category="Behavior"),
            PropSpec("page_size", int, 0, category="Behavior", minimum=0),
            _CONTEXT_MENU,
        ),
        ("on_select", "on_open", "on_check"),
    ),
    ComponentSpec(
        "ProgressBar",
        "Data Display",
        False,
        (
            PropSpec("value", float, 0, minimum=0),
            PropSpec("max", float, 100, minimum=1),
            PropSpec("indeterminate", bool, False, category="Behavior"),
            _TOOLTIP,
            PropSpec("color", Color, None, category="Appearance"),
            PropSpec("semantics_label", str, "", category="Accessibility"),
            *(replace(p, default=3 if p.name == "border_radius" else p.default) for p in _box(0)),
        ),
        (),
    ),
    ComponentSpec(
        "Chart",
        "Data Display",
        False,
        (
            PropSpec("kind", str, "bar", ("bar", "line", "pie")),
            PropSpec("series", Options, ()),
            PropSpec("legend", bool, True),
            _TOOLTIP,
            *(replace(p, default=_TABLE_SIZE.get(p.name, p.default)) for p in _box(0)),
            PropSpec("semantics_label", str, "", category="Accessibility"),
            _CONTEXT_MENU,
        ),
        (),
    ),
    ComponentSpec("MenuBar", "Menus", True, (_BGCOLOR, _DISABLED, _VISIBLE), ()),
    ComponentSpec(
        "ToolBar",
        "Menus",
        True,
        (
            _TOOLTIP,
            replace(_SPACING, default=4),
            *(replace(p, default=4 if p.name == "padding" else p.default) for p in _box(0)),
            _DISABLED,
            _CONTEXT_MENU,
        ),
        (),
    ),
    ComponentSpec(
        "StatusBar",
        "Menus",
        True,
        (
            _TOOLTIP,
            _SPACING,
            *(replace(p, default=6 if p.name == "padding" else p.default) for p in _box(0)),
            _DISABLED,
            _CONTEXT_MENU,
        ),
        (),
    ),
    ComponentSpec("ContextMenu", "Menus", True, (), ()),
    ComponentSpec(
        "Menu", "Menus", True, (PropSpec("text", str, "Menu"), _ICON, _DISABLED, _VISIBLE), ()
    ),
    ComponentSpec(
        "MenuItem",
        "Menus",
        False,
        (
            PropSpec("text", str, "Item"),
            _ICON,
            _SHORTCUT,
            PropSpec("checked", bool, False, category="Behavior"),
            _DISABLED,
            _VISIBLE,
        ),
        ("on_click",),
    ),
    ComponentSpec("Separator", "Menus", False, (_VISIBLE,), ()),
)

REGISTRY: dict[str, ComponentSpec] = {s.type: s for s in _SPECS}


def get_spec(type_name: str | None) -> ComponentSpec | None:
    return REGISTRY.get(type_name)


def node_props(type_name: str, parent_type: str | None = None) -> tuple[PropSpec, ...]:
    """The properties of a component, with the ones its container gives it."""
    spec, parent = get_spec(type_name), get_spec(parent_type)
    if spec is None:
        return ()
    return spec.props + (parent.child_props if parent else ())


# Each of these goes only in the ones it has here...
_PLACES = {
    "Tab": ("TabView",),
    "MenuBar": ("Form",),
    "StatusBar": ("Form",),
    "ContextMenu": ROOTS,
    "Menu": ("MenuBar", "Menu", "ContextMenu"),
    "MenuItem": ("Menu", "ContextMenu"),
    "Separator": ("Menu", "ContextMenu", "ToolBar", "StatusBar"),
}
_TAKE_ONLY_THEM = ("TabView", "MenuBar", "Menu", "ContextMenu")  # ...and these take no others


def can_contain(parent_type: str, child_type: str) -> bool:
    """Whether a container takes the component."""
    if child_type in _PLACES:
        return parent_type in _PLACES[child_type]
    return child_type not in ROOTS and parent_type not in _TAKE_ONLY_THEM
