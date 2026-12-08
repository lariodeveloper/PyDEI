from pydei.core.registry import CROSS_AXIS, MAIN_AXIS, REGISTRY, get_spec


def test_registry_has_prototype_components():
    assert set(REGISTRY) == {"Form", "Column", "Row", "Label", "Button", "TextField"}


def test_containers():
    assert {t for t, s in REGISTRY.items() if s.is_container} == {"Form", "Column", "Row"}


def test_button_spec():
    spec = get_spec("Button")
    assert spec.category == "Buttons"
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


def test_ci_failure_probe():
    assert False
