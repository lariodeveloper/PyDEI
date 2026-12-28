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

## Project settings

**Project > Project Settings…** has the data of your app. Nothing changes until you click **Save**.

On the **Application** tab:

- **Choose icon…** takes a PNG, JPG, BMP, WebP or ICO image. The app shows it in the title bar and in the taskbar the next time it runs. A square image of 256 pixels or more looks best. The Studio saves it as `src/assets/icon.ico`.
- **App name** is the name people see. The title of the main form changes with it, unless you gave the form another title. The name of the project's folder stays the same.
- **Version**, **Description**, **Company** and **Copyright** describe the app.
- **Main form** is the window the app starts with. The Studio shows the lines of `src/main.py` that change, and asks before changing them.

On the **Libraries** tab, check a library to install it and uncheck it to remove it. The app stops if it is running, and the **Console** shows each step. If the installation fails, the libraries go back to what they were. Only the libraries change: the Studio doesn't add or remove code. For a library that is not in the list, see [Add a package](run.md#add-a-package).

## Database

Projects with the **Database** library have a **Database** menu:

- **New Model…** creates a table's class in `src/db/models` and opens it. Add its columns there.
- **Create Migration…** compares your models with the database and writes the difference in a new file, called a migration. Read it before you go on. If nothing changed, the Studio says so.
- **Update Database** applies the migrations that are missing. Your app also does this each time it starts, so your users' databases follow yours.
- **Undo Last Migration…** takes the last migration out of the database and moves its file to the Recycle Bin. The tables and columns it created go with their data.
- **Migration History** lists the migrations in the **Console** and marks the current one.

Except for **New Model**, the items are off while your app is running.

!!! warning
    Do not undo a migration that is already on your users' computers. Create a new one instead.

## Open a project you don't know

Running a project, or just installing its packages, runs its code on your computer. So the Studio asks **Do you trust this project?** the first time you open a folder:

- **Trust and open**: everything works.
- **Open restricted**: you can read and edit the files and the forms, and preview a form. None of the project's code runs.
- **Cancel**: the project doesn't open, and the Studio asks again next time.

In restricted mode, a bar at the top says what is off: Run, Debug, the database commands, package installation, and code completion with its error checking. After you look at the code, click **Trust this project** in the bar to turn everything on.

To go back, use **File > Stop Trusting This Project**. It also stops the app if it is running.

The Studio remembers your answer for each folder. The projects you create in it are already trusted.
