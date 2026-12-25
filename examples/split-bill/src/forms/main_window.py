import asyncio

from services import bill

from .main_window_ui import MainWindowUI


class MainWindow(MainWindowUI):
    # Written by hand: the designer must keep this line.
    last = ""

    def on_split_button_click(self, event):
        total = float(self.total_field.value)
        people = int(self.people_field.value)
        if people < 1:
            self.result.value = "Enter at least one person"
            return
        self.last = bill.share(total, people)
        self.result.value = self.last

    async def on_save_button_click(self, event):
        if not self.last:
            self.result.value = "Split the bill first"
            return
        await asyncio.to_thread(bill.save, self.last)
        self.result.value = f"Saved: {self.last}"
