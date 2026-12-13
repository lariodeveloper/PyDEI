"""Every text shown by the Studio (RNF-012)."""

TEXT: dict[str, str] = {
    "app_title": "PyDEI Studio",
    "new_form": "New Form",
    "new_form_prompt": "Form name (snake_case, e.g. customer_form)",
    "save": "Save",
    "run": "Run",
    "stop": "Stop",
    "restart": "Restart",
    "running": "Running",
    "console": "Console",
    "clear": "Clear",
    "run_separator": "▶ Run {time}",
    "process_exited": "Process exited with code {code}",
    "process_stopped": "Process stopped",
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
    "sync_failed": "uv sync failed. See the console.",
    "recreate": "Recreate",
    "close": "Close",
    "source_fixed": "Updated the pydei-runtime path in pyproject.toml",
    # Two windows and the explorer (task 5)
    "designer_title": "PyDEI Designer",
    "menu_file": "File",
    "menu_run": "Run",
    "menu_view": "View",
    "menu_help": "Help",
    "new_file": "New File",
    "new_folder": "New Folder",
    "exit": "Exit",
    "explorer": "Explorer",
    "designer": "Designer",
    "about": "About",
    "about_text": "PyDEI Studio 0.2 (in development)\nA RAD IDE for Python desktop apps.",
    "no_form": "Open a form from the Explorer",
    "no_file": "Open a file from the Explorer",
    "read_only": "read only",
    "cannot_display": "Cannot display this file",
    "generated": "generated",
    "refresh": "Refresh",
    "more": "More actions",
    "rename": "Rename",
    "delete": "Delete",
    "new_name": "New name",
    "file_name": "Name",
    "delete_title": "Delete",
    "delete_files": "Move to the Recycle Bin?\n{files}",
    "unsaved_lost": "The open form has unsaved changes. They will be lost.",
    "delete_folder": "Move {name} and its {count} files to the Recycle Bin?",
}

# Startup: compiled PyDEI client (task 4.1)
CLIENT_MISSING = "PyDEI editor client not built. Run: uv run python scripts/build_client.py"
MONACO_MISSING = "Monaco editor files missing. Run: uv run python scripts/build_client.py"
CLIENT_SHADOWED = (
    "A build/windows folder in the current directory overrides the PyDEI client. "
    "Run the Studio from another folder."
)
