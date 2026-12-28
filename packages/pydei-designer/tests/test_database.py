"""The models of a project with a database (spec 2026-12-27-database-menu)."""

import pytest

from pydei.designer import (
    FileOpError,
    ProjectError,
    create_model,
    create_project,
    has_database,
    migrations_dir,
)


@pytest.fixture
def root(tmp_path):
    return create_project(tmp_path / "app", "app", tmp_path, libraries=["database"]).root


def test_only_a_project_with_the_folders_has_a_database(root, tmp_path):
    assert has_database(root)
    assert not has_database(create_project(tmp_path / "blank", "blank", tmp_path).root)
    (root / "src" / "db" / "migrations" / "env.py").unlink()
    assert not has_database(root)


def test_a_new_model_is_a_table_with_its_key(root):
    path = create_model(root, "bill_item")
    assert path == root / "src" / "db" / "models" / "bill_item.py"
    assert path.read_text("utf-8") == (
        "from sqlalchemy.orm import Mapped, mapped_column\n"
        "\n"
        "from db.base import Base\n"
        "\n"
        "\n"
        "class BillItem(Base):\n"
        '    __tablename__ = "bill_item"\n'
        "\n"
        "    id: Mapped[int] = mapped_column(primary_key=True)\n"
    )
    assert migrations_dir(root) == root / "src" / "db" / "migrations" / "versions"


@pytest.mark.parametrize("name", ["Bill", "2bill", "bill item", "class", ""])
def test_a_model_needs_a_name_in_snake_case(root, name):
    with pytest.raises(ProjectError, match="snake_case"):
        create_model(root, name)


def test_a_model_never_replaces_a_file(root):
    path = create_model(root, "bill")
    path.write_text("mine", "utf-8")
    with pytest.raises(FileOpError, match="already exists"):
        create_model(root, "bill")
    assert path.read_text("utf-8") == "mine"
