# Start Screen Implementation Plan

**Goal:** open the Studio with no folder, and create or open a project inside it.

**Spec:** `docs/desenvolvimento/specs/2026-12-26-start-screen-design.md`

## Review Focus

- Folder dialog cancelled, or a second click while it is open.
- A folder that is not empty, cannot be written, or has a broken `pyproject.toml`: the screen stays.
- Closing the window on the start screen, or while the designer window is opening: the process ends.
- `git init` failing after the project was created.
- A recent project whose folder is gone.

### Task 1: `designer/project.py` — `create_project(path, name, runtime_dir, gitignore=False)` creates only the minimum

### Task 2: `studio/projects.py` — `recent`, `remember`, `forget`, `find`, `create`, `prepare`, `open_in_new_studio`; `environment.git_init(root) -> str | None`

### Task 3: `studio/title_bar.py` (shared by both screens) and `studio/start_screen.py` — `StartScreen(page, studio).choose() -> Project`

### Task 4: `__main__.options(argv)`, `Studio(project_path | None, new_project)`, `run_studio` opens the designer after `ready`, File menu of the main window

### Task 5: guide, real Studio, documents
