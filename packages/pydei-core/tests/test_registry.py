from pydei.core.registry import CROSS_AXIS, MAIN_AXIS, PROP_CATEGORIES, REGISTRY, get_spec


def test_registry_has_prototype_components():
    assert set(REGISTRY) == {"Form", "Column", "Row", "Label", "Button", "TextField"}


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


def test_defaults_match_types_and_choices():
    for spec in REGISTRY.values():
        for p in spec.props:
            assert type(p.default) is p.type, (spec.type, p.name)
            if p.choices:
                assert p.default in p.choices


def test_every_property_has_a_known_category():
    found = {p.name: p.category for s in REGISTRY.values() for p in s.props}
    assert set(found.values()) == set(PROP_CATEGORIES)
    assert found["value"] == "General"
    assert found["expand"] == "Layout"
    assert found["bold"] == "Typography"
    assert found["disabled"] == "Behavior"
