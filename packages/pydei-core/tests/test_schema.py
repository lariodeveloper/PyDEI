"""The published JSON Schema is written by hand: it must describe the model."""

import dataclasses
import json
from importlib.resources import files

from pydei.core import FormDocument, Node

SCHEMA = json.loads((files("pydei.core") / "schema/pydeiform-1.schema.json").read_text("utf-8"))


def test_the_schema_has_the_fields_of_the_model():
    for model, schema in ((FormDocument, SCHEMA), (Node, SCHEMA["$defs"]["Node"])):
        fields = [f for f in dataclasses.fields(model) if f.name != "extra"]
        required = [f.name for f in fields if f.default_factory is dataclasses.MISSING]
        assert set(schema["properties"]) == {f.name for f in fields}
        assert schema["required"] == required
        assert schema["additionalProperties"] is True
