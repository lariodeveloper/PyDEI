"""PyDEI Core: form model, component registry, validation and serialization."""

from .model import SCHEMA_VERSION, FormDocument, Node
from .registry import (
    COLOR_ROLES,
    PROP_CATEGORIES,
    REGISTRY,
    SIDES,
    Color,
    ComponentSpec,
    Options,
    PropSpec,
    Spacing,
    get_spec,
)
from .serialization import FormError, dumps, load_form, loads, save_form
from .validation import (
    Issue,
    check_props,
    check_value,
    is_valid_method_name,
    is_valid_name,
    spacing_sides,
    validate,
)

__all__ = [
    "COLOR_ROLES",
    "PROP_CATEGORIES",
    "REGISTRY",
    "SCHEMA_VERSION",
    "SIDES",
    "Color",
    "ComponentSpec",
    "FormDocument",
    "FormError",
    "Issue",
    "Node",
    "Options",
    "PropSpec",
    "Spacing",
    "check_props",
    "check_value",
    "dumps",
    "get_spec",
    "is_valid_method_name",
    "is_valid_name",
    "load_form",
    "loads",
    "save_form",
    "spacing_sides",
    "validate",
]
