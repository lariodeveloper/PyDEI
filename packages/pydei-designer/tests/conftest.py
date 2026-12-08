import uuid

import pytest

from pydei.core import FormDocument, Node


def _node(type_, name, children=()):
    return Node(id=str(uuid.uuid4()), type=type_, name=name, children=list(children))


@pytest.fixture
def make_doc():
    """Form("main_window") > Column("column1") > one Button per name."""

    def make(names: list[str]) -> FormDocument:
        column = _node("Column", "column1", [_node("Button", n) for n in names])
        return FormDocument(schema_version=1, form=_node("Form", "main_window", [column]))

    return make


@pytest.fixture
def runtime(tmp_path):
    """A fake pydei-runtime package folder inside a fake workspace."""
    folder = tmp_path / "ws" / "packages" / "pydei-runtime"
    folder.mkdir(parents=True)
    (folder / "pyproject.toml").write_text('[project]\nname = "pydei-runtime"\n', encoding="utf-8")
    return folder
