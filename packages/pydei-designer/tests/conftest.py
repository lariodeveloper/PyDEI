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
