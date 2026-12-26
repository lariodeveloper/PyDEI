from pydei.core import check_value
from pydei.core.registry import CROSS_AXIS, MAIN_AXIS, PROP_CATEGORIES, REGISTRY, get_spec


def test_registry_has_the_components():
    fields = {"TextField", "TextArea", "CheckBox", "Select"}
    assert set(REGISTRY) == {"Form", "Column", "Row", "Label", "Button", "Image"} | fields


def test_containers():
    assert {t for t, s in REGISTRY.items() if s.is_container} == {"Form", "Column", "Row"}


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
        for p in spec.props:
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
    fields = ("TextField", "TextArea", "CheckBox", "Select")
    for name in ("Column", "Row", "Button", *fields):
        assert common <= {p.name for p in get_spec(name).props}
    for name in ("Label", "Image"):
        assert common - {"disabled"} <= {p.name for p in get_spec(name).props}
    for name in ("Label", "Button", *fields):
        assert text <= {p.name for p in get_spec(name).props}
    assert get_spec("Row").prop("padding").default == 0
    assert get_spec("Button").prop("padding").default is None  # the one Material gives it
