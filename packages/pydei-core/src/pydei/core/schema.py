"""JSON Schema of the .pydeiform format, generated from the Pydantic model."""

import json
from pathlib import Path

from .model import FormDocument

SCHEMA_PATH = Path(__file__).with_name("schema") / "pydeiform-1.schema.json"


def build_json_schema() -> dict:
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "PyDEI form (schema version 1)",
        **{k: v for k, v in FormDocument.model_json_schema().items() if k != "title"},
    }


if __name__ == "__main__":  # pragma: no cover
    text = json.dumps(build_json_schema(), indent=2, sort_keys=True) + "\n"
    SCHEMA_PATH.write_text(text, encoding="utf-8", newline="")
