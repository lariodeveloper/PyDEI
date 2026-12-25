# Events

An event calls a method of your form when something happens, such as a click.

## Create an event method

- **Double-click** a component in the Designer to create the method for its first event: `on_click` for a Button, `on_change` for a TextField.
- Or select the component, open the **Events** tab in the Object Inspector and click **Create**. There you choose the method's name and whether it is **sync** or **async**.

The Studio adds the method to your file and shows it in the editor. When the method already exists, the button says **Open** and takes you to it.

The Studio only *adds* methods to your file. It never changes or removes code you wrote.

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

## Use the components

Each component is an attribute of the form, with the name you gave it:

```python
name = self.name_field.value       # read what the user typed
self.status.value = f"Hi, {name}"  # change the screen
```

A wrong type or an invalid option raises an error that says what was expected.

The `event` argument has three fields:

- `event.name`: the event, such as `"on_click"`.
- `event.sender`: the component. Use it when several buttons share one method. It is `None` in the form's `on_load`.
- `event.data`: extra data of the event, when there is any.

## Errors

When a method raises an exception, the app keeps running. It shows a short message at the bottom of the window, and the full traceback goes to the Console.

## Beyond the PyDEI components

PyDEI draws its components with [Flet](https://flet.dev). When you need something PyDEI does not offer yet, the Flet control is in `.control`, as in `self.name_field.control`. The page is in `self.page`, once the form is on screen. This code depends on Flet, so keep it to a minimum.
