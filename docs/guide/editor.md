# Code editor

The main window has the project's files on the left and the code editor on the right. The editor is [Monaco](https://microsoft.github.io/monaco-editor/), the one used in VS Code, so most of its shortcuts work here too.

![The main window: Explorer, code editor and Console](images/studio.png)

## Explorer

- Click a file to open it. Clicking a `.pydeiform` file opens the form in the Designer.
- Right-click a file or folder to rename or delete it, or to create something inside a folder. Deleted files go to the Recycle Bin.
- A ● marks a file with unsaved changes.
- The generated `_ui.py` file is under its form. Click the arrow next to the form to see it. It is read only.

## Tabs

A single click opens a file in a preview tab, with its name in italics. The next file you open replaces it, unless you edit it first.

If a file changes outside the Studio, the editor reloads it. If you also have unsaved changes, it asks what to do.

## Code help

- **Autocomplete** opens while you type, or with ++ctrl+space++. It knows the components of your form: type `self.` to see them.
- **Problems** are underlined as you type and listed in the **Problems** tab at the bottom. Click one to go to it.
- **Go to definition:** press ++f12++ or ++ctrl++ + click on a name. ++alt+left++ goes back.

These features use the project's own Python environment, so they start working when the environment is ready.

## Find and replace

- In the open file: ++ctrl+f++ to find and ++ctrl+h++ to replace.
- In the whole project: ++ctrl+shift+f++. Click a result to open it.

## Breakpoints

A breakpoint marks a line where the [debugger](run.md#debug-the-app) stops. Click the margin to the left of the line number, or press ++f9++ on the line. A red dot appears; do it again to remove it. **Run > Remove All Breakpoints** clears the whole project.

- On a `def` or `class` line, the breakpoint goes to the first line of the body.
- Breakpoints follow your edits, and the Studio remembers them for each project.

Breakpoints work with **Debug**. **Run** ignores them.

## Shortcuts

| Shortcut | Action |
|---|---|
| ++ctrl+s++ | Save |
| ++ctrl+w++ | Close the tab |
| ++ctrl+f++ | Find in the file |
| ++ctrl+h++ | Replace in the file |
| ++ctrl+shift+f++ | Find in the project |
| ++ctrl+space++ | Autocomplete |
| ++f12++ | Go to definition |
| ++alt+left++ | Go back |
| ++f4++ | Go to the last error in the Console |
| ++f5++ | Debug, or continue when the app is paused |
| ++ctrl+f5++ | Run |
| ++shift+f5++ | Stop |
| ++ctrl+shift+f5++ | Restart |
| ++f6++ | Pause |
| ++f10++ | Step over |
| ++f11++ | Step into |
| ++shift+f11++ | Step out |
| ++f9++ | Add or remove a breakpoint |

## Theme

Choose **View > Theme** for a dark or light Studio, or **System** to follow Windows. The design area always follows Windows, because that is how your app will look.
