# Run Configurations Implementation Plan

**Goal:** named ways to run the app, with arguments, variables and a folder, saved with the project.

**Spec:** `docs/desenvolvimento/specs/2026-12-25-run-configurations-design.md`

## Review Focus

- Saving must not change any other byte of `pyproject.toml`, comments of the next table included.
- A Windows path in the arguments keeps its backslashes.
- A local value never reaches `pyproject.toml`.
- Renaming a configuration keeps its local values and the toolbar's choice.
- `pyproject.toml` open with unsaved changes when the dialog saves.

### Task 1: `run_config.py` (designer, 100% coverage), `test_run_config.py` — `RunConfig(name, file, args, folder, env, local_env)`, `load_run_configs(root) -> list[RunConfig]`, `save_run_configs(root, configs) -> None`, `check_run_configs(configs) -> None`, `split_args(text) -> list[str]`

### Task 2: `runner.py` — `args: list[str]`, `env: dict[str, str]`, `folder: Path | None`

### Task 3: `run_targets.py` — `RunTargets(root, prefs)`: `configs`, `values`, `chosen`, `reload()`, `choose(target)`, `current(scripts)`, `save(configs, values, renamed)`, `apply(runner, target) -> list[str]` (the variables with no value here)

### Task 4: `run_dialog.py` — `edit_run_configs(page, configs, values, files, selected, save) -> None`

### Task 5: `main_window.py`, `strings.py`, guide, real Studio
