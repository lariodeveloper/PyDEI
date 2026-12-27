from pydei.core import can_contain, check_value, node_props
from pydei.core.registry import (
    CROSS_AXIS,
    MAIN_AXIS,
    PROP_CATEGORIES,
    REGISTRY,
    ROOTS,
    get_spec,
)


def test_registry_has_the_components():
    fields = {"TextField", "TextArea", "CheckBox", "Select", "DatePicker", "NumberField"}
    fields |= {"RadioGroup"}
    layouts = {"Column", "Row", "Grid", "Stack", "FormView", "TabView", "Tab"}
    roots = {"Form", "Dialog"}
    menus = {"MenuBar", "ToolBar", "ContextMenu", "Menu", "MenuItem", "Separator"}
    menus |= {"StatusBar"}
    others = {"Label", "Button", "Image", "Table", "Chart", "ProgressBar"}
    assert set(REGISTRY) == roots | others | layouts | fields | menus


def test_containers():
    layouts = {t for t, s in REGISTRY.items() if s.category == "Layouts"}
    menus = {"MenuBar", "ToolBar", "StatusBar", "ContextMenu", "Menu"}
    found = {t for t, s in REGISTRY.items() if s.is_container}
    assert found == {"Form", "Dialog"} | menus | layouts - {"FormView"}


def test_a_container_gives_properties_to_its_children():
    def given(parent):
        return [p.name for p in node_props("Button", parent)[len(node_props("Button")) :]]

    assert given("Grid") == ["column_span"]
    assert given("Stack") == ["left", "top", "right", "bottom"]
    assert given("Column") == given(None) == given("Slider") == []
    assert node_props("Slider", "Column") == ()


def test_only_tabs_in_a_tab_view():
    assert can_contain("TabView", "Tab") and can_contain("Tab", "Grid")
    assert not can_contain("TabView", "Button") and not can_contain("Column", "Tab")


def test_where_the_menus_go():
    def places(child):
        return {t for t, s in REGISTRY.items() if s.is_container and can_contain(t, child)}

    assert places("MenuBar") == places("StatusBar") == {"Form"}
    assert places("ContextMenu") == {"Form", "Dialog"}
    assert places("Menu") == {"MenuBar", "Menu", "ContextMenu"}
    assert places("MenuItem") == {"Menu", "ContextMenu"}
    assert places("Separator") == {"Menu", "ContextMenu", "ToolBar", "StatusBar"}
    assert places("Button") == places("ToolBar") >= {"StatusBar"}
    assert not places("Button") & {"TabView", "MenuBar", "Menu", "ContextMenu"}


def test_button_spec():
    spec = get_spec("Button")
    assert spec.category == "Basic Controls"
    assert spec.events == ("on_click",)
    assert spec.prop("text").default == "Button"
    assert spec.prop("missing") is None


def test_alignment_choices():
    assert get_spec("Column").prop("alignment").choices == MAIN_AXIS
    assert get_spec("Row").prop("vertical_alignment").choices == CROSS_AXIS
    assert get_spec("Row").prop("vertical_alignment").default == "center"


def test_unknown_type():
    assert get_spec("Slider") is None


def test_defaults_are_valid_values():
    for spec in REGISTRY.values():
        for p in spec.props + spec.child_props:
            assert check_value(p, p.default) is None, (spec.type, p.name)


def test_every_property_has_a_known_category():
    found = {p.name: p.category for s in REGISTRY.values() for p in s.props}
    assert set(found.values()) == set(PROP_CATEGORIES)
    assert found["value"] == "General"
    assert found["expand"] == "Layout"
    assert found["bold"] == "Typography"
    assert found["disabled"] == "Behavior"
    assert found["bgcolor"] == "Appearance"
    assert found["semantics_label"] == "Accessibility"


def test_common_properties():
    common = {"width", "height", "min_width", "min_height", "max_width", "max_height"}
    common |= {"margin", "padding", "bgcolor", "border_radius", "visible", "disabled", "tooltip"}
    text = {"color", "font_family", "size", "bold", "italic", "semantics_label"}
    fields = ("TextField", "TextArea", "CheckBox", "Select", "DatePicker", "NumberField")
    for name in (
        "Column",
        "Row",
        "Grid",
        "Stack",
        "FormView",
        "TabView",
        "Button",
        "Table",
        *fields,
    ):
        assert common <= {p.name for p in get_spec(name).props}
    for name in ("Label", "Image"):
        assert common - {"disabled"} <= {p.name for p in get_spec(name).props}
    for name in ("Label", "Button", *fields):
        assert text <= {p.name for p in get_spec(name).props}
    assert get_spec("Row").prop("padding").default == 0
    assert get_spec("Button").prop("padding").default is None  # the one Material gives it


def test_a_root_is_in_nothing():
    assert ROOTS == ("Form", "Dialog")
    assert not can_contain("Column", "Dialog") and not can_contain("Dialog", "Form")
    assert can_contain("Dialog", "Table")
