# Debug your app

The debugger stops your app on a line of your code, shows the values at that moment and runs the code one line at a time. This page starts with an exercise. For a specific button or panel, go to [Start and stop](#start-and-stop) and the sections after it.

## Exercise: find two errors

Use the app from [Your first app](first-app.md). You will make it greet Ana Lu with her initials: `Hello, Ana Lu (AL)`. The code below has two errors on purpose.

### 1. Add the code

In `main_window.py`, add this function above `class MainWindow`:

```python
def initials(name):
    letters = ""
    for word in name.split(" "):
        letters = word[0]
    return letters.upper()
```

Then change `on_name_field_change` to use it:

```python
    def on_name_field_change(self, event):
        name = self.name_field.value
        self.status.value = f"Hello, {name} ({initials(name)})"
```

### 2. Find the error that stops the app

1. Press ++f5++ or click **Debug**. The app opens.
2. Type `Ana` in the app. The label says `Hello, Ana (A)`, so everything looks fine.
3. Type a space. The Studio comes to the front, stopped at `letters = word[0]`, with the message `IndexError: string index out of range` under the line.

![The Studio stopped at the line of the error, with the message under it and the Debug tab open](images/debug-error.png)

The **Debug** tab shows why. In **Variables**, `name` is `'Ana '`, with the space at the end, and `word` is `''`. There is no first letter in an empty text, so `word[0]` fails.

The empty word comes from `name.split(" ")`, which splits `'Ana '` into `'Ana'` and `''`. In **Call stack**, click `on_name_field_change` to see the line that called `initials`. Click `initials` to go back.

Without an argument, `split()` ignores extra spaces. Change the line to:

```python
    for word in name.split():
```

Press ++ctrl+shift+f5++ to restart the app with the fix.

### 3. Find the error without a message

Type `Ana Lu` in the app. It no longer stops, but the label says `Hello, Ana Lu (L)`. The `A` is missing. Nothing failed, so you choose where to stop:

1. In the Studio, click the margin to the left of the line number of `self.status.value = f"Hello, ...`, in `on_name_field_change`. A red dot appears: it is a breakpoint.
2. In the app, type one more letter: `Ana Luz`. The Studio stops at the breakpoint, before running the line.
3. Press ++f11++ (**Into**) to go into `initials`.
4. Press ++f10++ (**Over**) to run one line at a time, and watch `letters` in **Variables**. It becomes `'A'` in the first turn of the loop. In the second turn, it becomes `'L'`.

![The debugger inside the loop, with letters, name and word in the Variables list](images/debug-step.png)

The second letter replaced the first one instead of joining it. Change the line to:

```python
        letters += word[0]
```

Click the red dot to remove the breakpoint and press ++ctrl+shift+f5++. Type `Ana Lu`, and the label says `Hello, Ana Lu (AL)`.

## Start and stop

Click **Debug** or press ++f5++ to run the app under the debugger. It takes about a second longer to open than with **Run**. ++shift+f5++ stops the app, and ++ctrl+shift+f5++ starts it again with your latest changes.

The debugger stops the app at a [breakpoint](#breakpoints), on an [error](#stop-on-errors) or when you click **Pause**. The Studio then comes to the front and highlights the line that is about to run. The whole app is paused: its window stays on the screen but doesn't respond, and delivers your clicks when you continue.

## Breakpoints

A breakpoint marks a line where the debugger stops. Click the margin to the left of the line number, or press ++f9++ on the line. A red dot appears; do it again to remove it. **Run > Remove All Breakpoints** clears the whole project.

- You can add and remove breakpoints while the app runs.
- On a `def` or `class` line, the breakpoint goes to the first line of the body.
- Breakpoints follow your edits, and the Studio remembers them for each project.
- **Run** ignores breakpoints.

## Run line by line

| Button | Shortcut | What it does |
|---|---|---|
| **Continue** | ++f5++ | Runs until the next breakpoint |
| **Over** | ++f10++ | Runs this line and stops at the next one |
| **Into** | ++f11++ | Goes into the function that this line calls, if it is yours |
| **Out** | ++shift+f11++ | Runs to the end of this function |
| **Pause** | ++f6++ | Stops a running app |

An app that is waiting for the user has none of your code running, so **Pause** only takes effect when something happens in its window. It then stops at the `run(...)` line of `main.py`. To stop in an event method, use a breakpoint.

## See the values

While the app is paused, the **Debug** tab of the bottom panel shows:

- **Call stack:** the function that is running and the ones that called it. Click one to go to its line and see its variables.
- **Variables:** click an arrow to look inside an object. A component shows its name and properties. For a long value, click the button at the end of the row to read and copy all of it.

You can also point at a variable or an attribute in the code, such as `self.name_field.value`, to see its value.

## Stop on errors

When your code fails, the debugger stops at the line that caused the error and shows the message under it. If the error happens inside a library, it stops at your line that called the library. Errors that you handle with `try` and `except` don't stop the app.

Click **Continue** and the app goes on as usual: it shows the error in its window, and the full traceback goes to the [Console](run.md#console).

To turn this off, clear **Stop on errors** in the **Debug** tab. The Studio remembers your choice.

## Change the code while the app runs

You can edit the code and the forms, but the app keeps running the old version until you restart it: the status bar shows "Code changed: restart to apply". **Restart** debugs again if you were debugging.
