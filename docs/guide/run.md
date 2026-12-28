# Run and console

## Run the app

Click **Run** or press ++ctrl+f5++. The Studio:

1. saves the form and every open file;
2. updates the project's Python environment, if needed;
3. starts the app and opens the Console.

To stop the app, press ++shift+f5++ or close its window. To start it again with your latest changes, press ++ctrl+shift+f5++.

Stopping works like closing the window, so your app can still save its data. Put that code after `run(...)` in `main.py`:

```python
if __name__ == "__main__":
    run(MainWindow)
    save_notes()  # runs when the window closes
```

To ask something before the window closes, use the form's [`on_close`](events.md#ask-before-the-window-closes).

An app that doesn't close in 5 seconds is ended without finishing. Stop it a second time to end it right away. An app paused in the debugger is always ended right away.

## Debug the app

Click **Debug** or press ++f5++ to run the app under the debugger. It stops at your breakpoints and on errors, and shows the values of your variables. [Debug your app](debug.md) explains how, with an exercise.

## Choose what to run

The list next to the buttons says what runs. It starts with `src/main.py`, which opens the app's main form. Choose another file to run a script of your own. The Studio remembers your choice in each project.

### Run configurations

A run configuration starts the app with arguments, variables or another folder. To create one, choose **Edit Configurations…** in the same list or in the **Run** menu, then click **New**.

| Field | What it does |
|---|---|
| **File** | The script to run |
| **Arguments** | What the script gets in `sys.argv`. Use double quotes around text with spaces: `--name "Ana Lu"` |
| **Folder** | The folder the app runs in, from the project's folder |
| **Variables** | Environment variables, which your code reads with `os.environ` |

Your configurations are saved in the project's `pyproject.toml`. The value of a variable marked **Local** is not: it stays on this computer, so you can use it for a password without sending it to Git. On another computer, fill in the value again.

!!! warning
    The Studio keeps local values as plain text in your Windows user folder. They are not encrypted.

## Choose the Python version

The list on the right shows the project's Python version. It offers the versions from 3.12 on that uv finds on your computer. Changing it stops the app and creates the project's environment again.

To add a version to the list, install it with uv and reopen the Studio:

```bash
uv python install 3.13
```

## Console

The Console shows what the app prints. Errors are in red and warnings in yellow. The last line is green when the app ended well, and red when it ended with an error. Colors that your app prints, for example with [Rich](https://rich.readthedocs.io), show too. The Console keeps the last 5,000 lines. The buttons on the right copy all of them and clear the Console.

When an error shows a traceback, each file and line in it is underlined: click one to open the file there. Press ++f4++, or use **Run > Go to Last Error**, to go straight to the line of your code where the last error happened. ++alt+left++ goes back. With **Debug**, the app also [stops at the error](debug.md#stop-on-errors), and the traceback shows here when you continue.

A line that starts with `Display error:` means that the window could not show something. A grey box in place of a component, or an image that doesn't load, usually has one.

Drag the top edge of the panel to change its height, or click the arrow to collapse it.

!!! tip
    `print()` is the simplest way to see what your code is doing. To follow it line by line, [debug the app](debug.md).

## Run your tests

**Run > Run Tests** runs the tests in the `tests` folder with [pytest](https://docs.pytest.org) and shows the result in the Console: green for the tests that passed, red for the ones that failed and yellow for the ones that were skipped. When one fails, click its file and line to open it, or press ++f4++. The project needs the **Tests** library, which a standard project already has.

## Add a package

The most common libraries are in **Project > Project Settings…**, on the **Libraries** tab: check one and save.

For any other, use uv, because a project is a normal uv project. Open a terminal in the project's folder and add it:

```bash
uv add httpx
```

The next Run already uses it.
