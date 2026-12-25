from services import notes_store

from .main_window_ui import MainWindowUI


class MainWindow(MainWindowUI):
    # Written by hand: the designer must keep this line.
    def show_notes(self):
        notes = notes_store.load_notes()
        self.notes_label.value = "\n".join(notes) or "No notes yet"

    def on_add_button_click(self, event):
        note = self.note_field.value.strip()
        if note:
            notes_store.add_note(note)
            self.note_field.value = ""
            self.show_notes()

    def on_clear_button_click(self, event):
        notes_store.clear_notes()
        self.show_notes()

    def on_main_window_load(self, event):
        self.show_notes()
