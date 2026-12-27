# Contributing to PyDEI

Thanks for your interest in PyDEI! This guide explains how to set up the project, which rules the code follows, and how to send a change.

Issues and pull requests are welcome in English or Portuguese. Code, identifiers and commit messages are always in English.

## Before you start

- **Read the plan.** PyDEI is built from planning documents in [`docs/desenvolvimento/`](docs/desenvolvimento/) (in Portuguese). They are the sources of truth, in this order:
  1. `requisitos-do-projeto.md`: requirements, with IDs `RF-xxx` / `RNF-xxx`, and consolidated decisions (§23).
  2. `especificacao-tecnica-do-prototipo.md`: how the current version is built, with technical decisions in §13.
  3. `plano-de-implementacao.md`: the implementation tasks, with their interfaces and tests.
- **Open an issue first** for anything bigger than a small fix, so we can agree on the approach before you write code.
- **Respect the scope.** The current version has no debugger, undo/redo, CLI or packaging. Features for later versions belong to those versions.

## Setting up

You need Windows, [uv](https://docs.astral.sh/uv/) and Git. To open the Studio you also need Visual Studio Build Tools (C++ workload) and Windows Developer Mode, as the [installation guide](docs/guide/installation.md) explains. The tests run without them.

```bash
git clone https://github.com/lariodeveloper/PyDEI.git
cd PyDEI
uv sync          # creates .venv with the five packages and the dev tools
uv run pytest    # everything should pass
uv run python scripts/build_client.py   # only to open the Studio
```

## Everyday commands

```bash
uv run pytest                                              # all tests
PYDEI_UI_TESTS=1 uv run pytest packages/pydei-studio/tests/test_interface.py  # real windows: it moves your mouse
uv run pytest packages/pydei-core/tests/test_validation.py -v   # one file
uv run pytest packages/pydei-core packages/pydei-designer --cov=pydei.core --cov=pydei.designer --cov-branch --cov-fail-under=100
uv run ruff check . && uv run ruff format --check .        # lint and format
uv run --python 3.12 pytest                                # oldest supported Python
uv run pydei-studio <project_dir>                          # open the Studio
uv run --group docs mkdocs serve                           # preview the documentation site
```

If your editor keeps `.venv` locked, run the 3.12 tests in a separate environment: `UV_PROJECT_ENVIRONMENT=.venv312 uv run --python 3.12 pytest`.

## Rules the code follows

### Architecture

- The workspace has five packages under `packages/`, sharing the implicit namespace package `pydei`. Never create `src/pydei/__init__.py`.
- **`pydei.core` and `pydei.designer` must never import `flet`.** A test enforces this. All design logic must be testable without windows.
- User code never touches Flet directly: PyDEI components wrap Flet controls, and `.control` is the escape hatch.
- Layouts are container based (Column, Row), with no coordinates.

### Forms and generated files

- Each form is three files: `x.pydeiform`, `x_ui.py` (generated, never edited by hand) and `x.py` (the user's code).
- The designer only *adds* event methods to `x.py` and must leave every other byte unchanged (BOM, line endings, comments).
- `.pydeiform` serialization is deterministic: fixed field order, sorted keys, default values omitted, unknown fields preserved, UTF-8 without BOM, LF, trailing newline.

### Licenses and dependencies

- Anything that ships inside user apps (`pydei-core`, `pydei-runtime`) is **MIT-0**. The tools (`pydei-designer`, `pydei-editor`, `pydei-studio`) are **MIT**. Keep code in the package whose license fits it.
- New dependencies must have permissive licenses and must be listed in `THIRD_PARTY_LICENSES.md`. Tools embedded in the Studio must be pure Python.

### Studio UI

- All UI text is in English and lives only in `pydei/studio/strings.py`.

## Tests

- **Test first.** Write a failing test, watch it fail, then write the code that makes it pass. Bug fixes start with a test that reproduces the bug.
- `pydei.core` and `pydei.designer` require **100% line and branch coverage**.
- Name the requirement in tests when one applies (for example `RF-014`).
- Studio UI code is checked by hand: run the Studio and try the change before you open the PR.

## Branches and commits

- The project uses **git flow**. Each version is split into small tasks listed in `TAREFASxx.md` at the repository root (for 0.4: [`TAREFAS04.md`](TAREFAS04.md)).
- One task is one branch from `develop` (`feature/<topic>` or `bugfix/<topic>`, for example with `git flow feature start <topic>`) and one pull request **against `develop`**.
- `main` only receives releases (`git flow release start/finish X.Y.Z`, which also creates the tag) and hotfixes.
- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/), in English, with the package as the scope when it helps:

  ```
  feat(designer): insert event methods after trailing comments
  fix(runtime): leave expand unset when false so wrapping rows render
  docs: describe the .pydeiform format
  ```

- Mention the requirement ID in the commit body when one applies.
- Never skip the hooks (`--no-verify`).

## Changing a decision

If your change alters a documented decision, update the documents too, not just the code:

- the requirements (§23 of `requisitos-do-projeto.md`), and
- the technical specification (§13 of `especificacao-tecnica-do-prototipo.md`).

Non-trivial work follows **spec → plan → implementation**. New specs and plans go in `docs/desenvolvimento/specs/` and `docs/desenvolvimento/plans/`, named `YYYY-MM-DD-<slug>.md`.

## Pull request checklist

- [ ] `uv run pytest` passes, and so does `uv run --python 3.12 pytest`.
- [ ] Core and designer still have 100% coverage.
- [ ] `uv run ruff check .` and `uv run ruff format --check .` are clean.
- [ ] New behavior has tests that failed before the change.
- [ ] Docs are updated if a decision changed, and deferred items are in `docs/pendencias.md`.
- [ ] The pull request targets `develop`.
- [ ] UI changes were tried in the Studio.

CI runs these checks (tests on Python 3.12 and 3.14, coverage, ruff, `mkdocs build --strict`) on every pull request, and they must be green to merge.

## Reporting bugs

Open an issue with:

- what you did, what you expected, and what happened;
- your Windows version, and the output of `uv run python --version`;
- the `.pydeiform` file or a small project that reproduces the problem, if you can share it.

## License of contributions

By contributing, you agree that your contribution is licensed under the license of the package it touches: MIT for `pydei-designer` and `pydei-studio`, MIT-0 for `pydei-core` and `pydei-runtime`.
