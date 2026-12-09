"""PyDEI Designer: design-time logic with no user interface."""

from . import ops
from .code import CodeEditError, ensure_method
from .codegen import generate_ui_module, ui_path, user_path, write_ui_module
from .environment import (
    RUNTIME_PACKAGE,
    SourceResult,
    ensure_runtime_source,
    is_runtime_dir,
    runtime_source_path,
    sync_command,
    venv_python,
)
from .files import Entry, form_files, is_protected, list_tree
from .names import (
    default_handler_name,
    is_valid_form_name,
    next_component_name,
    pascal_case,
    ui_class_name,
    user_class_name,
)
from .ops import OperationError
from .project import (
    Project,
    ProjectError,
    create_form,
    create_project,
    list_forms,
    load_project,
    new_form_document,
    project_name_from_folder,
)

__all__ = [
    "Entry",
    "form_files",
    "is_protected",
    "list_tree",
    "RUNTIME_PACKAGE",
    "SourceResult",
    "ensure_runtime_source",
    "is_runtime_dir",
    "runtime_source_path",
    "sync_command",
    "venv_python",
    "CodeEditError",
    "OperationError",
    "Project",
    "ProjectError",
    "create_form",
    "create_project",
    "default_handler_name",
    "ensure_method",
    "generate_ui_module",
    "is_valid_form_name",
    "list_forms",
    "load_project",
    "new_form_document",
    "next_component_name",
    "ops",
    "pascal_case",
    "project_name_from_folder",
    "ui_class_name",
    "ui_path",
    "user_class_name",
    "user_path",
    "write_ui_module",
]
