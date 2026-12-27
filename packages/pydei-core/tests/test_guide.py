"""The user guide matches the registry, and its debug exercise has the errors it describes."""

import re
from pathlib import Path

import pytest

from pydei.core import COLOR_ROLES, REGISTRY, ROOTS

NO_COMMON = (*ROOTS, "Tab", "MenuBar", "Menu", "MenuItem", "Separator", "ContextMenu")

DOCS = Path(__file__).parents[3] / "docs" / "guide"
GUIDE = DOCS / "designer.md"


def shown(value):
    if value is None:
        return "auto"
    if isinstance(value, bool):
        return "on" if value else "off"
    return f"`{value}`" if value not in ("", ()) else "empty"


def section(title):
    text = GUIDE.read_text(encoding="utf-8")
    return re.search(rf"^### {title}\n(.*?)(?=^##|\Z)", text, re.M | re.S)[1]


def common(name):
    """The default values of the common properties the guide gives to a component."""
    rows = re.findall(
        r"^\| `(\w+)` \| (.+?) \| (.+?) \| (.+?) \|$", section("Common properties"), re.M
    )
    found = {}
    for prop, default, where, _ in rows:
        if where == "all" or f"`{name}`" in where:
            # A default may differ by component: "`0`, auto in `Button` and `TextField`"
            special = re.fullmatch(r"(\S+), auto in (.+)", default)
            found[prop] = "auto" if special and f"`{name}`" in special[2] else default.split(",")[0]
    return found


@pytest.mark.parametrize("name", REGISTRY)
def test_component_section(name):
    own = section(name)
    rows = re.findall(r"^\| `(\w+)` \| (.+?) \| (.+?) \|$", own, re.M)
    expected = {p.name: shown(p.default) for p in REGISTRY[name].props}
    if name in ROOTS:
        expected["title"] = "file name"  # what a new form gets
    shared = {} if name in NO_COMMON else common(name)
    documented = {prop: default for prop, default, _ in rows}
    assert not documented.items() & shared.items()  # a repeated one has another default
    assert shared | documented == expected
    for prop in REGISTRY[name].child_props:
        assert f"`{prop.name}`" in own
    texts = {prop: text for prop, _, text in rows}
    for prop in REGISTRY[name].props:
        for choice in prop.choices or ():
            assert prop.name in shared or f"`{choice}`" in texts[prop.name]
    events = re.findall(r"`(on_\w+)`", own)
    assert events == list(REGISTRY[name].events)


def test_theme_colors():
    listed = re.search(r"^Theme colors: (.+)$", GUIDE.read_text(encoding="utf-8"), re.M)[1]
    assert tuple(re.findall(r"`(\w+)`", listed)) == COLOR_ROLES


def test_debug_exercise():
    text = (DOCS / "debug.md").read_text(encoding="utf-8")
    code = re.search(r"```python\n(def initials.*?)```", text, re.S)[1]

    def initials(code, name):
        exec(code, scope := {})
        return scope["initials"](name)

    assert initials(code, "Ana") == "A"
    with pytest.raises(IndexError):
        initials(code, "Ana ")
    code = code.replace('split(" ")', "split()")
    assert initials(code, "Ana Lu") == "L"
    assert initials(code.replace("letters = word", "letters += word"), "Ana Lu") == "AL"
