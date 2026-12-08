import asyncio
import time

from .main_window_ui import MainWindowUI


class MainWindow(MainWindowUI):
    # Hand-written comment: the Studio must keep this line.

    def on_sync_button_click(self, event):
        self.status.value = "sync working..."
        time.sleep(3)
        self.status.value = "sync done"

    async def on_async_button_click(self, event):
        self.status.value = "async working..."
        await asyncio.sleep(3)
        self.status.value = "async done"

    def on_text_field1_change(self, event):
        pass
