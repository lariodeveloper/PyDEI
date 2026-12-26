# Run without the Studio

A PyDEI project is a normal Python project. The Studio helps you write it, but the app does not need the Studio to run.

## Start the app

In the project's folder:

```bash
uv run python src/main.py
```

uv creates the environment the first time.

## What is in the project

| Path | What it is |
|---|---|
| `pyproject.toml` | Dependencies and settings. The PyDEI settings are in `[tool.pydei]` |
| `src/main.py` | Starts the app with its main form |
| `src/forms/` | The forms |
| `.gitignore` | What Git leaves out. Only in projects created with **Use Git** |

A blank project starts with only these. Add folders as you need them. The Designer creates `src/assets/` when you add the first image.

## The files of a form

Each form is three files with the same base name:

| File | What it is | Who edits it |
|---|---|---|
| `main_window.pydeiform` | The layout, as JSON | The Designer |
| `main_window_ui.py` | A class with one attribute per component | Nobody: it is generated when you save the form |
| `main_window.py` | Your code | You |

Keep all three in version control. The `.pydeiform` file is always written in the same order, so its changes are easy to review.

## Use the project on another computer

`pydei-runtime`, the library your app uses, is not on PyPI yet. The project points to it by its path in your `PyDEI` folder:

```toml
[tool.uv.sources]
pydei-runtime = { path = "../PyDEI/packages/pydei-runtime", editable = true }
```

On another computer, clone PyDEI too and correct this path. Opening the project in the Studio corrects it for you.

Packaging the app as a Windows installer is planned for version 0.5.

## License of your app

Everything from PyDEI that goes inside your app is under the MIT-0 license. You can sell or publish the app under any license, with no PyDEI notice. Other libraries, such as Flet, have their own licenses.
