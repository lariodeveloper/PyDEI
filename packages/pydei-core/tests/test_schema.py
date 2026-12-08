import json

from pydei.core.schema import SCHEMA_PATH, build_json_schema


def test_published_schema_is_up_to_date():
    published = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    assert published == build_json_schema(), "run: uv run python -m pydei.core.schema"


def test_schema_describes_document():
    schema = build_json_schema()
    assert {"schema_version", "form"} <= set(schema["required"])
