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

An app that doesn't close in 5 seconds is ended without finishing. Stop it a second time to end it right away. An app paused in the debugger is always ended right away.

## Debug the app

Click **Debug** or press ++f5++ to run the app under the debugger. It takes about a second longer to open, and stops at your [breakpoints](editor.md#breakpoints).

When it stops, the Studio comes to the front and highlights the line that is about to run. The whole app is paused: its window stays on the screen but doesn't respond, and delivers your clicks when you continue.

| Button | Shortcut | What it does |
|---|---|---|
| **Continue** | ++f5++ | Runs until the next breakpoint |
| **Over** | ++f10++ | Runs this line and stops at the next one |
| **Into** | ++f11++ | Goes into the function that this line calls, if it is yours |
| **Out** | ++shift+f11++ | Runs to the end of this function |
| **Pause** | ++f6++ | Stops a running app |

An app that is waiting for the user has none of your code running, so **Pause** only takes effect when something happens in its window. It then stops at the `run(...)` line of `main.py`. To stop in an event method, use a breakpoint.

### See the values

While the app is paused, the **Debug** tab of the bottom panel shows:

- **Call stack:** the function that is running and the ones that called it. Click one to go to its line and see its variables.
- **Variables:** click an arrow to look inside an object. A component shows its name and properties. For a long value, click the button at the end of the row to read and copy all of it.

You can also point at a variable or an attribute in the code, such as `self.note_field.value`, to see its value.

### Stop on errors

When your code fails, the debugger stops at the line that caused the error and shows the message under it, with the variables in the **Debug** tab. If the error happens inside a library, it stops at your line that called the library. Errors that you handle with `try` and `except` don't stop the app.

Click **Continue** and the app goes on as usual: it shows the error in its window, and the full traceback goes to the Console.

To turn this off, clear **Stop on errors** in the **Debug** tab. The Studio remembers your choice.

### Change things while the app runs

You can add and remove breakpoints while the app runs. You can also edit the code and the forms, but the app keeps running the old version until you restart it: the status bar shows "Code changed: restart to apply". **Restart** debugs again if you were debugging.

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

The Console shows what the app prints. Errors are in red. It keeps the last 5,000 lines. The buttons on the right copy all of them and clear the Console.

When an error shows a traceback, each file and line in it is underlined: click one to open the file there. Press ++f4++, or use **Run > Go to Last Error**, to go straight to the line of your code where the last error happened. ++alt+left++ goes back.

A line that starts with `Display error:` means that the window could not show something. A grey box in place of a component, or an image that doesn't load, usually has one.

Drag the top edge of the panel to change its height, or click the arrow to collapse it.

!!! tip
    `print()` is the simplest way to see what your code is doing. To follow it line by line, [debug the app](#debug-the-app).

## Add a package

A project is a normal uv project. To use a library, open a terminal in the project's folder and add it:

```bash
uv add httpx
```

The next Run already uses it.
