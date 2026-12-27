# Projects

## Create or open a project

Start the Studio with no folder to see the start screen:

```bash
uv run pydei-studio
```

- **New Project** creates a project in an empty folder, with a Git repository if **Use Git** is on. [Your first app](first-app.md) shows the steps.
- **Existing Project** opens the folder of a project: the one with `pyproject.toml`.
- **File > Recent Projects** has the last ten.

With a project open, these items in the File menu open the other project in a second Studio.

## Standard, custom or blank

A **blank project** has only what an app needs to run.

A **standard project** also has folders for each part of a larger app, and libraries for the database, passwords, web APIs, spreadsheets and PDF files. It has no ready-made screens or tables. Its `README.md` says what goes in each folder and shows how to create your first table.

A **custom project** has the same folders, with only the libraries you check in the list. Ready-made code comes with its library: the `db` folder, for example, is there only with **Database**.

The Studio installs the libraries when it opens the new project, and the **Console** shows each step. This needs the internet the first time. If it fails, the project stays there: click **Run** to try again.

## Open a project you don't know

Running a project, or just installing its packages, runs its code on your computer. So the Studio asks **Do you trust this project?** the first time you open a folder:

- **Trust and open**: everything works.
- **Open restricted**: you can read and edit the files and the forms, and preview a form. None of the project's code runs.
- **Cancel**: the project doesn't open, and the Studio asks again next time.

In restricted mode, a bar at the top says what is off: Run, Debug, package installation, and code completion with its error checking. After you look at the code, click **Trust this project** in the bar to turn everything on.

To go back, use **File > Stop Trusting This Project**. It also stops the app if it is running.

The Studio remembers your answer for each folder. The projects you create in it are already trusted.
