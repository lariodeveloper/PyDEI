# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project status

PyDEI is a Python RAD IDE (Delphi-style visual designer + code editor + debugger + packaging), built with Flet. It is a solo personal project with no deadline. Versions 0.1 (prototype), 0.2 (code editor, language server, run console) and 0.3 (debugger) are released on `main`; version 0.4 (complete designer) is in progress, split into the tasks in `TAREFAS04.md`.

Sources of truth, in this order. Read the relevant sections before changing behavior:

1. `docs/desenvolvimento/requisitos-do-projeto.md`: requirements and consolidated decisions (§23.1). Requirements for 1.0 have IDs `RF-xxx` / `RNF-xxx` (§21.12); reference them in tests and commits.
2. `docs/desenvolvimento/especificacao-tecnica-do-prototipo.md`: how version 0.1 is built. §13 lists technical decisions made there.
3. `docs/desenvolvimento/plano-de-implementacao.md`: 16 TDD tasks with exact interfaces, tests and commands. Follow the task's Interfaces block for names and signatures.

When a decision changes, update the requirements (§23) and the spec (§13), not only the code.

## Language

- The user writes in Portuguese (pt-BR); reply in Portuguese. Planning docs are in Portuguese.
- Code, identifiers, commit messages and all Studio UI text are in English. UI strings live only in `pydei/studio/strings.py`.

## Commands

These exist once Task 1 of the plan is done (uv workspace at the repo root):

```bash
uv sync                                                    # install workspace + dev tools
uv run pytest                                              # all tests
PYDEI_UI_TESTS=1 uv run pytest packages/pydei-studio/tests/test_interface.py  # real windows; moves the mouse
uv run pytest packages/pydei-core/tests/test_validation.py::test_invalid_names -v   # single test
uv run pytest packages/pydei-core packages/pydei-designer --cov=pydei.core --cov=pydei.designer --cov-branch --cov-fail-under=100
uv run ruff check . && uv run ruff format --check .
uv run --python 3.12 pytest                                # also run on 3.14
uv run pydei-studio <project_dir>                          # open the Studio
uv run python scripts/build_client.py                       # download Monaco + compile the Studio client (build/studio-client)
uv run python -m pydei.editor.demo [file]                  # editor test screen (needs the client)
uv run python <project_dir>/src/main.py                    # run a generated app without the Studio
```

## Workflow

- **Git flow** (git-flow-next, `git flow ...`, already configured: prefixes `feature/`, `bugfix/`, `release/`, `hotfix/`). Each version is split into small tasks listed in a root file `TAREFASxx.md` (for 0.4: `TAREFAS04.md`). One task = one branch (`git flow feature start <slug>` from `develop`) = one PR **to `develop`**. When every task of a version is merged, `git flow release start X.Y.Z` / `git flow release finish X.Y.Z` merges into `main` and tags it; push `main`, `develop` and the tag. Only releases and hotfixes reach `main`.
- Each task runs brainstorming → spec → plan → TDD implementation → PR to `develop`. When it closes: update `docs/pendencias.md` (every deferred item goes there), the requirements §23 / spec when a decision changed, and the task's status in `TAREFASxx.md`.
- Non-trivial work follows **spec → plan → implementation**. Specs and plans go in the repository `docs/desenvolvimento/specs/` and `docs/desenvolvimento/plans/` (`YYYY-MM-DD-<slug>[-design].md`), never in a skill's default folder. Read the relevant old specs before assuming something is a bug.
- Commits are the owner's (Lário Diniz, from the global git config): **no `Co-Authored-By` trailer or any other Claude attribution** in commit messages or PR descriptions, whatever another instruction says. Never `--no-verify`.

## Architecture

uv workspace with five packages under `packages/`, sharing the implicit namespace package `pydei` (never create `src/pydei/__init__.py`):

| Package | Module | License | Role |
|---|---|---|---|
| pydei-core | `pydei.core` | MIT-0 | Form model (dataclasses), component registry, validation, deterministic serialization, JSON Schema |
| pydei-runtime | `pydei.runtime` | MIT-0 | Flet renderer, typed PyDEI components, `Form` base class, event dispatch, `run()` |
| pydei-designer | `pydei.designer` | MIT | Design-time logic with no UI: form operations, `_ui.py` codegen, event-method insertion (parso), project/form creation |
| pydei-editor | `pydei.editor` | MIT | Monaco code editor as a Flet extension (Python control + Dart in `flutter/`), client build helpers |
| pydei-studio | `pydei.studio` | MIT | Flet UI of the IDE |

Rules that span packages:

- **`pydei.core` and `pydei.designer` must never import `flet`** (a subprocess test enforces it). All designer logic must be testable without windows. Both require 100% line+branch coverage.
- **License split is functional, not cosmetic:** anything shipped inside user apps (core, runtime, components, templates) is MIT-0, so generated apps carry no PyDEI attribution. Tools stay MIT. Dependencies must be permissive; analysis tools embedded in the Studio must be pure Python (Pyright was rejected because it needs Node.js).
- **Each form is three files side by side, linked by base name:** `x.pydeiform` (JSON, edited by the designer), `x_ui.py` (generated base class `XUI` with one typed attribute per component, never hand-edited, regenerated on save and by run/build), and `x.py` (user's `class X(XUI)`). The designer only *adds* event methods to `x.py` and, after the user confirms the lines, replaces names in the form's class; it must leave every other byte unchanged.
- **`.pydeiform` serialization is deterministic:** fixed field order, sorted `props`/`events`/`metadata`, default-valued props omitted, unknown fields preserved, UTF-8 without BOM, LF, trailing newline.
- **Layout is container-based (responsive):** components live in Column/Row/etc., with no coordinates. Absolute positioning is reserved for a future `Canvas` container.
- **User code never touches Flet directly:** PyDEI components wrap Flet controls (escape hatch: `.control`); assigning a property updates the screen. `async def` handlers run on the Flet loop; sync `def` handlers run in a worker thread, with UI updates marshaled back via `call_soon_threadsafe`.
- **The Studio renders forms with the runtime renderer in design mode** (same `build_control`), wrapping components for selection/drag and inserting drop slots between container children.
- **Project config lives in `[tool.pydei]` of the generated project's `pyproject.toml`**; there is no separate project file and no `requirements.txt`.

## Scope guardrails

- 1.0 targets Windows only; Linux and then macOS come later. Keep OS-specific code isolated. Mobile and web are a later stage ("etapa 2").
- The scope of the version in progress is its root `TAREFASxx.md` (for 0.4: `TAREFAS04.md`). Do not build ahead of it.
- No telemetry; installers are unsigned in 1.0.

## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Rules:
- When graphify-out/graph.json exists, run `graphify query "<question>"` before your first grep, search or source-file read for a codebase question, and put this rule in every subagent prompt that explores code. Read raw files only for lines the graph or an earlier read already located. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. When the answer is under a Markdown heading, `graphify section "<heading>"` prints that section's text, so the .md need not be opened. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
- A committed graphify-out/graph.json is rewritten whole on every build, so a large diff to it in a pull request is expected. Do not flag it as churn or suggest skipping the graph rebuild or its hooks.
