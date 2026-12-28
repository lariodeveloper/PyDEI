# Code editor

The main window has the project's files on the left and the code editor on the right. The editor is [Monaco](https://microsoft.github.io/monaco-editor/), the one used in VS Code, so most of its shortcuts work here too.

![The main window: Explorer, code editor and Console](images/studio.png)

## Explorer

- Click a file to open it. Double-click it to go straight to the text. Clicking a `.pydeiform` file opens the form in the Designer.
- Press ++f2++ to rename the file or folder you clicked.
- A new file opens in a tab, ready to type.
- Right-click a file or folder to rename or delete it, or to create something inside a folder. Deleted files go to the Recycle Bin. Renaming a form [changes everything that uses it](designer.md#rename-a-form); renaming a folder does not change the imports in your code.
- Drag a file or folder to another folder to move it, or to the empty space below the list to move it to the project's folder. The files of a form move together. The imports in your code do not change, so fix them afterwards.
- Changes made by other programs appear when you come back to the Studio.
- A ● marks a file with unsaved changes.
- The generated `_ui.py` file is under its form. Click the arrow next to the form to see it. It is read only.

## Tabs

A single click opens a file in a preview tab, with its name in italics. The next file you open replaces it, unless you edit it first.

When two open files have the same name, each tab shows its folder: `users.py services`. Stop the mouse over any tab to see its path.

The next time you open the project, its tabs come back. Both windows also open where you left them.

If a file changes outside the Studio, the editor reloads it. If you also have unsaved changes, it asks what to do.

## Code help

- **Autocomplete** opens while you type, or with ++ctrl+space++. It knows the components of your form: type `self.` to see them.
- **Problems** are underlined as you type and listed in the **Problems** tab at the bottom. Click one to go to it.
- **Go to definition:** press ++f12++ or ++ctrl++ + click on a name. ++alt+left++ goes back.

These features use the project's own Python environment, so they start working when the environment is ready.

## Find and replace

- In the open file: ++ctrl+f++ to find and ++ctrl+h++ to replace.
- In the whole project: ++ctrl+shift+f++ to find and ++ctrl+shift+h++ to replace. Click a result to open it.

The project search includes the text you have not saved yet. To limit it, fill **Files to include** or **Files to exclude** with patterns separated by commas: `*.py`, `src/forms/`.

When you replace in the project, each result shows the old text crossed out and the new text. Replace one result, one file or everything with **Replace All**. With **Use regular expression** on, `$1` is the first group.

!!! warning
    In open files, the change goes to the tab and ++ctrl+z++ undoes it. Files that are not open are saved right away, and that cannot be undone.

Form files (`.pydeiform`) and their generated `_ui.py` appear in the results but are never replaced: change them in the Designer.

## Breakpoints

Click the margin to the left of a line number, or press ++f9++, to mark a line where the debugger stops. See [Debug your app](debug.md#breakpoints).

## Shortcuts

| Shortcut | Action |
|---|---|
| ++ctrl+s++ | Save |
| ++f2++ | Rename the file selected in the Explorer |
| ++ctrl+w++ | Close the tab |
| ++ctrl+f++ | Find in the file |
| ++ctrl+h++ | Replace in the file |
| ++ctrl+shift+f++ | Find in the project |
| ++ctrl+shift+h++ | Replace in the project |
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
