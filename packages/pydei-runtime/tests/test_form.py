import asyncio
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent / "data"))
from main_window_ui import MainWindowUI  # noqa: E402

from pydei.runtime.components import Button, Label  # noqa: E402


class MainWindow(MainWindowUI):
    def on_button1_click(self, event):
        self.label1.value = "clicked"


def test_components_are_attributes():
    form = MainWindow()
    assert isinstance(form.label1, Label) and isinstance(form.button1, Button)
    assert form.label1.value == "Hello"
    assert set(form.components) == {"column1", "label1", "button1"}
    assert form.page is None and len(form.controls) == 1


def test_event_is_bound_to_flet_control():
    form = MainWindow()
    assert form.button1.control.on_click is not None


def test_bound_event_runs_handler():
    form = MainWindow()

    class FletEvent:
        data = None

    asyncio.run(form.button1.control.on_click(FletEvent()))
    assert form.label1.value == "clicked"


def test_missing_handler_warns():
    class NoHandler(MainWindowUI):
        pass

    with pytest.warns(UserWarning, match="on_button1_click"):
        NoHandler()


def test_no_load_event():
    assert MainWindow().load_event() is None


def test_class_without_pydeiform_fails():
    from pydei.runtime import Form

    with pytest.raises(TypeError):
        Form()
