from pydei.designer.names import (
    default_handler_name,
    is_valid_form_name,
    next_component_name,
    pascal_case,
    ui_class_name,
    user_class_name,
)


def test_class_names():
    assert pascal_case("main_window") == "MainWindow"
    assert user_class_name("customer_form2") == "CustomerForm2"
    assert ui_class_name("main_window") == "MainWindowUI"


def test_form_names():
    assert is_valid_form_name("main_window")
    assert not any(map(is_valid_form_name, ["MainWindow", "1form", "main-window", "class", "_x"]))


def test_handler_name():
    assert default_handler_name("button1", "on_click") == "on_button1_click"
    assert default_handler_name("text_field1", "on_submit") == "on_text_field1_submit"


def test_next_name_uses_smallest_free_number(make_doc):
    doc = make_doc(["button1", "button3"])
    assert next_component_name(doc, "Button") == "button2"
    assert next_component_name(doc, "TextField") == "textfield1"
