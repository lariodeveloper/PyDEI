from .main_window_ui import MainWindowUI


class MainWindow(MainWindowUI):
    x = 1

    class Meta:
        ordering = 1

    def on_button1_click(self, event):
        pass
