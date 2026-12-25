"""The user guide matches the registry, and its debug exercise has the errors it describes."""

import re
from pathlib import Path

import pytest

from pydei.core import REGISTRY

DOCS = Path(__file__).parents[3] / "docs" / "guide"
GUIDE = DOCS / "designer.md"


def shown(value):
    if isinstance(value, bool):
        return "on" if value else "off"
    return f"`{value}`" if value != "" else "empty"


@pytest.mark.parametrize("name", REGISTRY)
def test_component_section(name):
    section = re.search(
        rf"^### {name}\n(.*?)(?=^##|\Z)", GUIDE.read_text(encoding="utf-8"), re.M | re.S
    )[1]
    rows = re.findall(r"^\| `(\w+)` \| (.+?) \| (.+?) \|$", section, re.M)
    expected = {p.name: shown(p.default) for p in REGISTRY[name].props}
    if name == "Form":
        expected["title"] = "file name"  # what a new form gets
    assert {prop: default for prop, default, _ in rows} == expected
    texts = {prop: text for prop, _, text in rows}
    for prop in REGISTRY[name].props:
        for choice in prop.choices or ():
            assert f"`{choice}`" in texts[prop.name]
    events = re.findall(r"`(on_\w+)`", section)
    assert events == list(REGISTRY[name].events)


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
