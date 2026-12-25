# Run and console

## Run the app

Click **Run** or press ++f5++. The Studio:

1. saves the form and every open file;
2. updates the project's Python environment, if needed;
3. starts the app and opens the Console.

To stop the app, press ++shift+f5++ or close its window. To start it again with your latest changes, press ++ctrl+shift+f5++.

## Choose what to run

The list next to the buttons says which file runs. It starts with `src/main.py`, which opens the app's main form. Choose another file to run a script of your own. The Studio goes back to `src/main.py` the next time you open the project.

## Choose the Python version

The list on the right shows the project's Python version. It offers the versions from 3.12 on that uv finds on your computer. Changing it stops the app and creates the project's environment again.

To add a version to the list, install it with uv and reopen the Studio:

```bash
uv python install 3.13
```

## Console

The Console shows what the app prints. Errors are in red. It keeps the last 5,000 lines, and the button on the right clears it.

Drag the top edge of the panel to change its height, or click the arrow to collapse it.

!!! tip
    `print()` is the simplest way to see what your code is doing. A debugger is planned for version 0.3.

## Add a package

A project is a normal uv project. To use a library, open a terminal in the project's folder and add it:

```bash
uv add httpx
```

The next Run already uses it.
