from pathlib import Path

import pytest

from pydei.designer.code import CodeEditError, ensure_method

CASES = Path(__file__).parent / "data" / "code"
NAMES = sorted(p.name.removesuffix(".before.py") for p in CASES.glob("*.before.py"))


@pytest.mark.parametrize("case", NAMES)
def test_inserts_method_preserving_everything_else(tmp_path, case):
    target = tmp_path / "main_window.py"
    target.write_bytes((CASES / f"{case}.before.py").read_bytes())
    assert ensure_method(target, "MainWindow", "on_button1_click", is_async=False) is True
    assert target.read_bytes() == (CASES / f"{case}.after.py").read_bytes()


def test_all_required_cases_exist():
    assert len(NAMES) == 12


def test_async_method(tmp_path):
    target = tmp_path / "main_window.py"
    target.write_text("class MainWindow:\n    pass\n", encoding="utf-8", newline="")
    ensure_method(target, "MainWindow", "on_save_click", is_async=True)
    assert "    async def on_save_click(self, event):\n        pass\n" in target.read_text(
        encoding="utf-8"
    )


def test_bom_is_preserved(tmp_path):
    target = tmp_path / "main_window.py"
    target.write_bytes(b"\xef\xbb\xbfclass MainWindow:\n    pass\n")
    ensure_method(target, "MainWindow", "on_x", is_async=False)
    assert target.read_bytes() == (
        b"\xef\xbb\xbfclass MainWindow:\n    pass\n\n    def on_x(self, event):\n        pass\n"
    )


@pytest.mark.parametrize(
    "code",
    [
        b"class MainWindow:\n    async def on_button1_click(self, e):\n        ...\n",
        b"class MainWindow:\n    @property\n    def on_button1_click(self):\n        ...\n",
        b"class MainWindow:\n    def on_button1_click(self, e):\n        ...\n",
    ],
)
def test_existing_method_is_left_alone(tmp_path, code):
    target = tmp_path / "main_window.py"
    target.write_bytes(code)
    assert ensure_method(target, "MainWindow", "on_button1_click", is_async=False) is False
    assert target.read_bytes() == code


def test_nested_method_with_same_name_does_not_count(tmp_path):
    target = tmp_path / "main_window.py"
    target.write_bytes(
        b"class MainWindow:\n    class Meta:\n        def on_x(self):\n            pass\n"
    )
    assert ensure_method(target, "MainWindow", "on_x", is_async=False) is True


@pytest.mark.parametrize(
    "code",
    [
        b"class Other:\n    pass\n",
        b"def f():\n    class MainWindow:\n        pass\n",
        b"class MainWindow: pass\n",
        b"\xff\xfe",
    ],
)
def test_unusable_file_is_left_untouched(tmp_path, code):
    target = tmp_path / "main_window.py"
    target.write_bytes(code)
    with pytest.raises(CodeEditError):
        ensure_method(target, "MainWindow", "on_x", is_async=False)
    assert target.read_bytes() == code


def test_missing_file(tmp_path):  # Review focus 5
    with pytest.raises(CodeEditError):
        ensure_method(tmp_path / "gone.py", "MainWindow", "on_x", is_async=False)
    assert not (tmp_path / "gone.py").exists()
