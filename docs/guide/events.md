# Events

An event calls a method of your form when something happens, such as a click.

## Create an event method

- **Double-click** a component in the Designer to create the method for its first event: `on_click` for a Button, `on_change` for a TextField. In the **Component Tree**, press ++enter++. The method is **sync**.
- Or select the component, open the **Events** tab in the Object Inspector and click **Create**. There you choose the method's name and whether it is **sync** or **async**.

The Studio adds the method to your file and shows it in the editor. The Designer says that it was created and shows the **Events** tab. In the **Component Tree**, a lightning bolt marks the components with events: rest the mouse on it to see their methods. When the method already exists, the button says **Open** and takes you to it.

The Studio only *adds* methods to your file and, when you confirm it, replaces names. It never changes or removes anything else.

## Change the method of an event

In the **Events** tab, click the name of the method to open a menu:

- **A method from the list** calls that method from now on. The list has the methods of your form that can receive an event, so several components can share one.
- **New method…** creates another one.
- **Rename…** changes the name in your code and in every event of the form that uses it. You see the lines before anything changes.
- **Unbind** makes the event call nothing. The method stays in your code: delete it there if you don't need it.

A red name with a warning sign means that your code has no method with this name. Click **Create** to add it, or choose another one. The same sign is in the **Component Tree**, so you can see it before you run the app.

When you rename a component whose method is missing and your code already has the method with the new name, the event starts to call that one.

## Sync or async

Both kinds keep the window responsive, so choose by what the method does:

| Write | When | Where it runs |
|---|---|---|
| `def` | Ordinary code, including slow calls such as reading a big file or `time.sleep` | In a worker thread |
| `async def` | Code that uses `await`, such as an async HTTP library | On the window's own loop |

```python
def on_sync_button_click(self, event):
    time.sleep(3)  # fine: this is a worker thread
    self.status.value = "done"

async def on_async_button_click(self, event):
    await asyncio.sleep(3)  # fine: await lets the window work
    self.status.value = "done"
```

!!! warning
    Never block inside an `async def`. A `time.sleep(3)` there freezes the window for three seconds. Use `await asyncio.sleep(3)`, or make the method a plain `def`.

A `def` method can start again before the last call has finished. To avoid a second click, disable the button while you work:

```python
def on_save_button_click(self, event):
    self.save_button.disabled = True
    try:
        save_everything()
    finally:
        self.save_button.disabled = False
```

## Ask before the window closes

The form's `on_close` runs when the user closes the window. Return `False` to keep it open; anything else lets it close:

```python
def on_main_window_close(self, event):
    if self.changed and not AskToLeave().show():
        return False
```

`AskToLeave` is a [dialog](designer.md#dialogs) of yours. If the method fails, the window stays open and shows the error, so nothing is lost. If it fails again the next time, the window closes.

To close the window from your code, such as in an **Exit** button, call `self.close()`. It asks `on_close` too, so the method above can keep the window open.

When you stop the app from the Studio, it has 5 seconds to close, even if `on_close` returns `False`.

## Use the components

Each component is an attribute of the form, with the name you gave it:

```python
name = self.name_field.value       # read what the user typed
self.status.value = f"Hi, {name}"  # change the screen
```

A wrong type or an invalid option raises an error that says what was expected.

The `event` argument has three fields:

- `event.name`: the event, such as `"on_click"`.
- `event.sender`: the component. Use it when several buttons share one method. It is `None` in the form's own events, such as `on_load`.
- `event.data`: extra data of the event, when there is any.

## Errors

When a method raises an exception, the app keeps running. It shows a short message at the bottom of the window, and the full traceback goes to the Console.

## Beyond the PyDEI components

PyDEI draws its components with [Flet](https://flet.dev). When you need something PyDEI does not offer yet, the Flet control is in `.control`, as in `self.name_field.control`. The page is in `self.page`, once the form is on screen. What your event method changes in them shows when the method ends. If you keep one of these controls in a variable and change it later, or in a function you gave to Flet, call its `update()`. This code depends on Flet, so keep it to a minimum.
