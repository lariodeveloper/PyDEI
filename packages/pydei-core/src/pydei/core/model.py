"""Model of a .pydeiform document. Plain dataclasses: every app loads this when it starts, and
importing Pydantic took longer than reading the form."""

from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

SCHEMA_VERSION = 1


@dataclass(kw_only=True)
class Node:
    id: str
    type: str
    name: str
    props: dict[str, Any] = field(default_factory=dict)
    events: dict[str, str] = field(default_factory=dict)
    children: list["Node"] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)  # fields this version does not know


@dataclass(kw_only=True)
class FormDocument:
    schema_version: int
    form: Node
    metadata: dict[str, Any] = field(default_factory=dict)
    extra: dict[str, Any] = field(default_factory=dict)

    def iter_nodes(self) -> Iterator[Node]:
        """Depth-first walk, starting at the form node."""
        stack = [self.form]
        while stack:
            node = stack.pop()
            yield node
            stack.extend(reversed(node.children))
