from pathlib import Path

import pytest
from parso.utils import split_lines

from pydei.designer.code import (
    CodeEditError,
    MethodInsert,
    apply_edits,
    ensure_method,
    find_method,
    form_methods,
    plan_method,
    plan_rename,
    read_code,
    rename_in_file,
)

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


def _apply(text: str, ins: MethodInsert) -> str:
    lines = split_lines(text, keepends=True)
    if ins.line > len(lines):
        return text + ins.text
    return "".join(lines[: ins.line - 1]) + ins.text + "".join(lines[ins.line - 1 :])


@pytest.mark.parametrize("case", NAMES)
def test_plan_matches_ensure_method(case):
    before = (CASES / f"{case}.before.py").read_bytes().removeprefix(b"\xef\xbb\xbf").decode()
    after = (CASES / f"{case}.after.py").read_bytes().removeprefix(b"\xef\xbb\xbf").decode()
    ins = plan_method(before, "MainWindow", "on_button1_click", is_async=False)
    assert _apply(before, ins) == after


def test_plan_returns_none_when_method_exists():
    assert plan_method("class A:\n    def f(self, e):\n        pass\n", "A", "f", False) is None


def test_plan_without_final_newline_appends():
    ins = plan_method("class A:\n    pass", "A", "f", False)
    assert ins == MethodInsert(3, "\n\n    def f(self, event):\n        pass\n")


def test_plan_errors_name_no_file():
    with pytest.raises(CodeEditError, match="^Class B not found$"):
        plan_method("class A:\n    pass\n", "B", "f", False)
    with pytest.raises(CodeEditError, match="body on one line$"):
        plan_method("class A: pass\n", "A", "f", False)


def test_find_method():
    text = "class A:\n    x = 1\n\n    async def on_x(self, event):\n        pass\n"
    assert find_method(text, "A", "on_x") == (4, 15)
    assert find_method(text, "A", "missing") is None
    assert find_method(text, "B", "on_x") is None


FORM = '''class MainWindow(MainWindowUI):
    """on_save_click"""

    def on_save_click(self, event):  # on_save_click
        self.save.text = "é😀"; self . save.enabled = False
        other.save.text = f"{self.save.text}"
        x.self.save = self.save_all
        self.on_save_click(None)

    class Inner:
        def on_save_click(self):
            self.save


class Other:
    def on_save_click(self):
        self.save
'''
NAMES_MAP = {"save": "confirm", "on_save_click": "on_confirm_click"}


def test_rename_changes_only_the_names_of_the_class():
    edits = plan_rename(FORM, "MainWindow", NAMES_MAP)
    assert apply_edits(FORM, edits) == FORM.replace(
        "    def on_save_click(self, event):", "    def on_confirm_click(self, event):", 1
    ).replace(
        'self.save.text = "é😀"; self . save.enabled',
        'self.confirm.text = "é😀"; self . confirm.enabled',
    ).replace("{self.save.text}", "{self.confirm.text}").replace(
        "self.on_save_click(None)", "self.on_confirm_click(None)"
    )
    assert [(e.line, e.column) for e in edits] == [(4, 9), (5, 14), (5, 39), (6, 35), (8, 14)]


def test_rename_without_uses_or_class():
    assert plan_rename(FORM, "MainWindow", {"gone": "save"}) == []
    assert plan_rename(FORM, "Missing", NAMES_MAP) == []


@pytest.mark.parametrize(
    "line", ["def confirm(self): ...", "confirm = 1", "def f(self): self.confirm"]
)
def test_rename_to_a_used_name(line):
    text = f"class A(B):\n    {line}\n    def g(self): self.save\n"
    with pytest.raises(CodeEditError, match="confirm"):
        plan_rename(text, "A", {"save": "confirm"})


def test_rename_in_file_keeps_bom_and_crlf(tmp_path):
    target = tmp_path / "a.py"
    raw = b"\xef\xbb\xbfclass A(B):\r\n\tdef f(self): self.save \r\n"
    target.write_bytes(raw)
    text = read_code(target)
    rename_in_file(target, plan_rename(text, "A", {"save": "ok"}))
    assert target.read_bytes() == raw.replace(b"save", b"ok")


def test_form_methods():
    text = """class A(AUI):
    def ok(self, event): ...
    async def also(self, event, more=1, *a, k=2, **b): ...
    def any(self, *args): ...
    def none(self): ...
    def two(self, a, b): ...
    def keyword(self, event, *, k): ...
    @staticmethod
    def decorated(event): ...
    x = 1
"""
    found = form_methods(text, "A")
    assert found.names == {
        "ok", "also", "any", "none", "two", "keyword", "decorated",
    }  # fmt: skip
    assert found.handlers == ["ok", "also", "any"]
    assert found.complete
    assert not form_methods("class A(AUI, Mixin): ...", "A").complete
    assert form_methods("class A: ...", "A").complete
    assert form_methods("x = 1", "A") is None
