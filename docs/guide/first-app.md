# Your first app

In this tutorial you build a small app from scratch. It greets you while you type and has two buttons that take three seconds to finish without freezing the window.

![The finished app: a text field, two buttons and a label that says "Hello, Ana"](images/app.png)

## 1. Create the project

From the `PyDEI` folder, open the Studio:

```bash
uv run pydei-studio
```

1. Click **New Project**.
2. Leave **Use Git** on if you want a Git repository in the project folder.
3. Click **Blank project** and choose an empty folder. Create one called `hello` next to the `PyDEI` folder: the project takes the folder's name.

The new project has one form, `main_window`, already open in the Designer.

To come back to a project later, click **Existing Project**, or use **File > Recent Projects**. With a project open, the same items in the File menu open the other project in a second Studio. You can also give the folder on the command line: `uv run pydei-studio ../hello`.

## 2. Draw the form

In the **PyDEI Designer** window, drag components from **Components** into the design area. A blue strip shows where the component will land.

1. Drag a **TextField** onto *drop here*.
2. Drag a **Row** below the TextField.
3. Drag two **Buttons** into the Row, side by side.
4. Drag a **Label** below the Row.

If a component lands in the wrong place, drag it to the right one.

## 3. Set the properties

Click each component and change these properties in the **Object Inspector**. Press ++enter++ or ++tab++ to apply a value.

| Component | `name` | Other property |
|---|---|---|
| TextField | `name_field` | `label`: `Your name` |
| First Button | `sync_button` | `text`: `Sync 3s` |
| Second Button | `async_button` | `text`: `Async 3s` |
| Label | `status` | `value`: `Ready` |

The names matter: your code uses them to reach each component.

![The Designer with the finished form and the label selected](images/designer.png)

## 4. Add the event methods

1. Double-click the TextField. The Studio creates the method `on_name_field_change` and shows it in the main window.
2. Go back to the Designer and double-click **Sync 3s**. This creates `on_sync_button_click`.
3. Select **Async 3s**, open the **Events** tab in the Object Inspector and click **Create** next to `on_click`. Choose **async** and confirm.

## 5. Write the code

In the main window, make `main_window.py` look like this:

```python
import asyncio
import time

from .main_window_ui import MainWindowUI


class MainWindow(MainWindowUI):

    def on_name_field_change(self, event):
        self.status.value = f"Hello, {self.name_field.value}"

    def on_sync_button_click(self, event):
        self.status.value = "sync working..."
        time.sleep(3)
        self.status.value = "sync done"

    async def on_async_button_click(self, event):
        self.status.value = "async working..."
        await asyncio.sleep(3)
        self.status.value = "async done"
```

Assigning a property, as in `self.status.value = ...`, updates the screen.

## 6. Run it

Press ++ctrl+f5++ or click **Run**. The Studio saves your files and starts the app.

![The main window with the code, the Console and the app running](images/studio.png)

Type your name, and the label greets you. Then click a button and keep typing: the window still responds while the button's method works. [Events](events.md) explains why.

To stop the app, close its window or press ++shift+f5++.

## Next steps

- [Debug your app](debug.md): find two errors in this same app.
- [Designer](designer.md): every component and property.
- [Events](events.md): when to use `def` and when to use `async def`.
- [Run without the Studio](without-studio.md): your project is a normal Python app.

The repository has a finished project like this one in `examples/hello`.
