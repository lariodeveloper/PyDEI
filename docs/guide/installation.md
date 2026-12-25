# Installation

PyDEI has no installer yet, so you run the Studio from its source code. You set it up once, and that includes compiling the Studio's window client, which carries the code editor.

## What you need

- **Windows 10 or 11.**
- **[Git](https://git-scm.com/).**
- **[uv](https://docs.astral.sh/uv/getting-started/installation/)**, which installs Python for you if it is missing.
- **[Visual Studio Build Tools](https://visualstudio.microsoft.com/downloads/)** with the *Desktop development with C++* workload. The client is a native Windows program.
- **Windows Developer Mode**, turned on in the Windows Settings under *For developers*. The build needs it to create symbolic links.

## Set up the Studio

Run these commands in a terminal:

```bash
git clone https://github.com/lariodeveloper/PyDEI.git
cd PyDEI
uv sync
uv run python scripts/build_client.py
```

The last command downloads the Monaco editor and Flutter and compiles the client. It takes about 5 minutes the first time. After that, it only compiles again when something changed.

## Open the Studio

Open the example project to check that everything works:

```bash
uv run pydei-studio examples/hello
```

Two windows open: the main window, with the code editor, and the **PyDEI Designer**, where you draw forms. When the Studio finishes preparing the project's Python environment, the **Run** button turns yellow.

Next, build [your first app](first-app.md).

## Update

Close the Studio, then run:

```bash
git pull
uv sync
uv run python scripts/build_client.py
```

## Common problems

`PyDEI editor client not built` or `Monaco editor files missing`
:   Run `uv run python scripts/build_client.py`.

`flet build failed`
:   Check that the C++ workload is installed and that Developer Mode is on, then run the script again.

`A build/windows folder in the current directory overrides the PyDEI client`
:   Start the Studio from another folder, such as the `PyDEI` folder.

`uv was not found`
:   Install uv, open a new terminal and start the Studio again.

The build stops while copying files
:   Close the Studio first. Windows does not replace a program that is running.

`uv sync failed`, or the environment is broken
:   Read the error in the Console. If the message offers **Recreate**, it deletes the project's `.venv` folder and creates it again. Your code is not touched.
