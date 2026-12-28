"""The models and migrations of a project made with the Database library (no Flet)."""

from pathlib import Path

from .files import create_file
from .names import is_valid_form_name, pascal_case
from .project import ProjectError

_MODEL = """\
from sqlalchemy.orm import Mapped, mapped_column

from db.base import Base


class {name}(Base):
    __tablename__ = "{table}"

    id: Mapped[int] = mapped_column(primary_key=True)
"""


def _models_dir(root: Path) -> Path:
    return root / "src" / "db" / "models"


def migrations_dir(root: Path) -> Path:
    return root / "src" / "db" / "migrations" / "versions"


def has_database(root: Path) -> bool:
    """Whether the project has the folders of the standard one for models and migrations."""
    return _models_dir(root).is_dir() and (migrations_dir(root).parent / "env.py").is_file()


def create_model(root: Path, table: str) -> Path:
    """Create the file of a model that has only its key. ProjectError or FileOpError if not."""
    if not is_valid_form_name(table):
        raise ProjectError(f"Invalid model name {table!r}: use snake_case, e.g. order_item")
    path = create_file(_models_dir(root), f"{table}.py")
    text = _MODEL.format(name=pascal_case(table), table=table)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path
