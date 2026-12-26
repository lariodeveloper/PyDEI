<div align="center">

# PyDEI

**A visual RAD IDE for Python: design forms by dragging components, write the logic in Python.**

[![CI](https://github.com/lariodeveloper/PyDEI/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/lariodeveloper/PyDEI/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Flet](https://img.shields.io/badge/Flet-1.1.4-0175C2?logo=flutter&logoColor=white)](https://flet.dev/)
[![Monaco](https://img.shields.io/badge/editor-Monaco-007ACC?logo=visualstudiocode&logoColor=white)](https://microsoft.github.io/monaco-editor/)
[![Version](https://img.shields.io/badge/version-0.3.0-orange)](#roadmap)
[![Platform](https://img.shields.io/badge/platform-Windows-0078D6?logo=windows&logoColor=white)](#roadmap)
[![License](https://img.shields.io/badge/license-MIT%20%2F%20MIT--0-green)](#license)
[![uv](https://img.shields.io/badge/managed%20with-uv-DE5FE9)](https://docs.astral.sh/uv/)
[![Ruff](https://img.shields.io/badge/code%20style-ruff-D7FF64?logo=ruff&logoColor=black)](https://docs.astral.sh/ruff/)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen)](CONTRIBUTING.md)
[![Built with Claude Code](https://img.shields.io/badge/built%20with-Claude%20Code-D97757?logo=anthropic&logoColor=white)](#built-with-ai)
[![Made in Brazil](https://img.shields.io/badge/made%20in-Brazil%20🇧🇷-009C3B)](#made-in-brazil)

</div>

---

PyDEI (**Py**thon + **D**evelop, **E**mpacotar (package), **I**mplantar (deploy)) brings the productivity of classic RAD tools like Delphi to Python. You build the user interface visually, set properties in an Object Inspector, bind events to Python methods, and run the app. Your code stays plain Python.

> [!WARNING]
> PyDEI is an early version. It has a visual designer, a code editor, a debugger and a runtime, but no installer yet. Formats and APIs may still change.

## Features

- **Visual designer:** drag components from the library into containers, reorder them, and move them between containers.
- **Code editor:** Monaco with tabs, autocomplete, errors as you type, go to definition, and search in the whole project.
- **Run and console:** run, stop and restart the app from the Studio, and choose the project's Python version.
- **Debugger:** breakpoints, stepping, variables, call stack and stop on errors, in sync and async event methods.
- **Responsive layouts:** forms use Column and Row containers instead of fixed coordinates, so they adapt to the window size.
- **Object Inspector:** edit properties and create event handlers, sync (`def`) or async (`async def`).
- **Your code is safe:** the designer only *adds* event methods to your file and, when you confirm it, replaces names. It never changes any other byte.
- **Runs without the IDE:** a generated project is a normal Python app that runs with `python src/main.py`.
- **Apps without strings attached:** everything shipped inside your app (core and runtime) is MIT-0, so your app does not have to carry a PyDEI notice.

## How a form works

Each form is three files that sit side by side:

| File | What it is | Who edits it |
|---|---|---|
| `main_window.pydeiform` | The form layout, as deterministic JSON | The designer |
| `main_window_ui.py` | Generated base class with one typed attribute per component | Nobody (regenerated on save) |
| `main_window.py` | Your class, where the event methods live | You |

```python
import asyncio

from .main_window_ui import MainWindowUI


class MainWindow(MainWindowUI):
    async def on_async_button_click(self, event):
        self.status.value = "working..."  # assigning a property updates the screen
        await asyncio.sleep(3)
        self.status.value = "done"
```

Sync handlers run in a worker thread, and async handlers run on the UI loop. Either way, the window stays responsive.

## Quick start

You need Windows, [uv](https://docs.astral.sh/uv/), Git, Visual Studio Build Tools with the *Desktop development with C++* workload, and Windows Developer Mode turned on. uv installs Python for you if it is missing.

```bash
git clone https://github.com/lariodeveloper/PyDEI.git
cd PyDEI
uv sync
uv run python scripts/build_client.py  # compile the Studio's client (about 5 min the first time)
uv run pydei-studio examples/hello     # open the example project in the Studio
```

The [installation guide](https://lariodeveloper.github.io/PyDEI/guide/installation/) explains each step. To start a new project, point the Studio at an empty folder. It offers to create the project there:

```bash
uv run pydei-studio path/to/my_app
```

Press **Run** in the Studio, or run the app yourself:

```bash
uv run python examples/hello/src/main.py
```

## Project layout

PyDEI is a uv workspace with five packages that share the `pydei` namespace:

| Package | License | Role |
|---|---|---|
| `pydei-core` | MIT-0 | Form model, component registry, validation, serialization, JSON Schema |
| `pydei-runtime` | MIT-0 | Flet renderer, typed components, `Form` base class, event dispatch |
| `pydei-designer` | MIT | Design-time logic with no UI: form operations, code generation, code editing |
| `pydei-editor` | MIT | The Monaco code editor as a Flet extension |
| `pydei-studio` | MIT | The IDE itself, built with Flet |

## Roadmap

| Version | Scope |
|---|---|
| **0.1** | Prototype: core, `.pydeiform` format, basic designer and runtime ✅ |
| **0.2** | Code editor based on [Monaco](https://microsoft.github.io/monaco-editor/) (the editor behind VS Code) with a language server, run and console ✅ |
| **0.3** | Debugger: breakpoints, stepping, variables, call stack and stop on errors ✅ |
| 0.4 | Complete designer and the 1.0 component set |
| 0.5 | Windows installer builds and CLI |
| 1.0 | Stabilization, documentation and release |

Version 1.0 targets Windows. Linux and macOS come next, followed by mobile and web.

## Documentation

The [user guide](https://lariodeveloper.github.io/PyDEI/) covers installation, a first app, the designer, events and the code editor. Its source is in [`docs/guide/`](docs/guide/).

The planning documents (requirements, technical specification and implementation plan) are in [`docs/desenvolvimento/`](docs/desenvolvimento/). They are written in Portuguese.

## Contributing

Contributions are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) to set up the environment and learn the project rules.

## Built with AI

PyDEI is being built with *vibe coding*, using [Claude Code](https://claude.com/claude-code) as the main tool. I want to learn this new way of building software, and see where it works and where it does not, on a real project of my own.

I make the product decisions and review the work. Claude Code helps write the specs and plans and writes most of the code, which I check before anything is merged. Every task follows the same process: a design spec, an implementation plan, test-driven development, and a pull request reviewed before merge. The specs and plans are in [`docs/desenvolvimento/`](docs/desenvolvimento/).

## Made in Brazil

PyDEI is designed and built in Brazil 🇧🇷, as an independent open source project. Issues and discussions are welcome in English or Portuguese.

## License

The tools (`pydei-designer`, `pydei-editor` and `pydei-studio`) are under the [MIT License](LICENSE). Everything that ships inside your apps (`pydei-core` and `pydei-runtime`) is under [MIT-0](packages/pydei-core/LICENSE), which needs no attribution. Third-party licenses are listed in [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).

## Author

Made by **Lário Diniz**. Find me as **@lariodiniz** on social media. These are the ones I use most:

[![Instagram](https://img.shields.io/badge/Instagram-@lariodiniz-E4405F?logo=instagram&logoColor=white)](https://www.instagram.com/lariodiniz/)
[![Bluesky](https://img.shields.io/badge/Bluesky-@lariodiniz-0285FF?logo=bluesky&logoColor=white)](https://bsky.app/profile/lariodiniz.bsky.social)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-lariodiniz-0A66C2?logo=linkedin&logoColor=white)](https://www.linkedin.com/in/lariodiniz/)
[![Email](https://img.shields.io/badge/email-lario.developer%40gmail.com-EA4335?logo=gmail&logoColor=white)](mailto:lario.developer@gmail.com)
