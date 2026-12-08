from .main_window_ui import MainWindowUI


class MainWindow(MainWindowUI):
    def on_load(self, event):
        self.label1.value = 'hi'

    def on_button1_click(self, event):
        pass
