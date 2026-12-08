"""Pydantic model of a .pydeiform document."""

from collections.abc import Iterator
from typing import Any

from pydantic import BaseModel, ConfigDict

SCHEMA_VERSION = 1


class Node(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str
    type: str
    name: str
    props: dict[str, Any] = {}
    events: dict[str, str] = {}
    children: list["Node"] = []


class FormDocument(BaseModel):
    model_config = ConfigDict(extra="allow")

    schema_version: int
    form: Node
    metadata: dict[str, Any] = {}

    def iter_nodes(self) -> Iterator[Node]:
        """Depth-first walk, starting at the form node."""
        stack = [self.form]
        while stack:
            node = stack.pop()
            yield node
            stack.extend(reversed(node.children))
