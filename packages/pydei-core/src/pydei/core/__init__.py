"""PyDEI Core: form model, component registry, validation and serialization."""

from .model import SCHEMA_VERSION, FormDocument, Node
from .registry import PROP_CATEGORIES, REGISTRY, ComponentSpec, PropSpec, get_spec
from .serialization import FormError, dumps, load_form, loads, save_form
from .validation import Issue, check_value, is_valid_method_name, is_valid_name, validate

__all__ = [
    "PROP_CATEGORIES",
    "REGISTRY",
    "SCHEMA_VERSION",
    "ComponentSpec",
    "FormDocument",
    "FormError",
    "Issue",
    "Node",
    "PropSpec",
    "check_value",
    "dumps",
    "get_spec",
    "is_valid_method_name",
    "is_valid_name",
    "load_form",
    "loads",
    "save_form",
    "validate",
]
