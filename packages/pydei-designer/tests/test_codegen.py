from pathlib import Path

from pydei.core import loads
from pydei.designer.codegen import generate_ui_module, ui_path, user_path, write_ui_module

DATA = Path(__file__).parent / "data"


def test_matches_expected_output():
    doc = loads((DATA / "canonical.pydeiform").read_text(encoding="utf-8"))
    expected = (DATA / "main_window_ui.expected.py").read_text(encoding="utf-8")
    assert generate_ui_module(doc, "main_window") == expected


def test_generated_code_compiles():
    doc = loads((DATA / "canonical.pydeiform").read_text(encoding="utf-8"))
    compile(generate_ui_module(doc, "main_window"), "main_window_ui.py", "exec")


def test_unknown_type_uses_component(make_doc):
    doc = make_doc(["a"])
    doc.form.children[0].children[0].type = "Slider"
    code = generate_ui_module(doc, "main_window")
    assert "    a: Component\n" in code and "Component" in code.splitlines()[2]


def test_empty_form_has_only_pydeiform(make_doc):
    doc = make_doc([])
    doc.form.children = []
    code = generate_ui_module(doc, "main_window")
    assert "components" not in code
    assert code.endswith('class MainWindowUI(Form):\n    __pydeiform__ = "main_window.pydeiform"\n')
    compile(code, "main_window_ui.py", "exec")


def test_paths(tmp_path):
    form = tmp_path / "main_window.pydeiform"
    assert ui_path(form).name == "main_window_ui.py"
    assert user_path(form).name == "main_window.py"


def test_write_is_deterministic(tmp_path, make_doc):
    form = tmp_path / "main_window.pydeiform"
    first = write_ui_module(form, make_doc(["a"])).read_bytes()
    assert write_ui_module(form, make_doc(["a"])).read_bytes() == first
    assert b"\r\n" not in first


def test_a_dialog_has_its_own_base_class(make_doc):
    doc = make_doc(["ok"])
    doc.form.type = "Dialog"
    code = generate_ui_module(doc, "edit_customer")
    assert "from pydei.runtime import Dialog\n" in code
    assert "class EditCustomerUI(Dialog):\n" in code
