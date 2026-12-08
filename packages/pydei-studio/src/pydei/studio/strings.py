"""Every text shown by the Studio (RNF-012)."""

TEXT: dict[str, str] = {
    "app_title": "PyDEI Studio",
    "new_form": "New Form",
    "new_form_prompt": "Form name (snake_case, e.g. customer_form)",
    "open_form": "Open Form",
    "save": "Save",
    "run": "Run",
    "stop": "Stop",
    "palette": "Palette",
    "tree": "Components",
    "design_area": "Design Area",
    "properties": "Properties",
    "events": "Events",
    "inspector": "Object Inspector",
    "no_selection": "Select a component",
    "create": "Create",
    "cancel": "Cancel",
    "ok": "OK",
    "yes": "Yes",
    "no": "No",
    "name": "name",
    "method_name": "Method name",
    "sync": "sync",
    "async": "async",
    "unsaved_changes": "The form has unsaved changes. Discard them?",
    "create_project_prompt": "There is no PyDEI project in {path}. Create one here?",
    "create_project_title": "New project",
    "error": "Error",
    "cannot_open_form": "Cannot open {name}",
    "form_warnings": "Opened with warnings: {warnings}",
    "app_running": "App started",
    "drop_here": "drop here",
    "preparing_env": "Preparing Python environment…",
    "env_error_title": "Python environment",
    "uv_not_found": (
        "uv was not found. Install it from https://docs.astral.sh/uv/ and reopen the project."
    ),
    "runtime_not_found": (
        "PyDEI Studio must run from the PyDEI source workspace to set up projects "
        "(pydei-runtime is not on PyPI yet)."
    ),
    "sync_failed": "uv sync failed:\n\n{output}",
    "recreate": "Recreate",
    "close": "Close",
    "source_fixed": "Updated the pydei-runtime path in pyproject.toml",
}
