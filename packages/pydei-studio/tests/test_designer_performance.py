"""The designer sends only what a change touched (RNF-003), and what is on screen is the same as
drawing the whole form again."""

import asyncio
import dataclasses
import functools
import random
import time
from types import SimpleNamespace

import flet as ft
import msgpack
import pytest
from flet.controls.base_control import BaseControl
from flet.controls.context import _context_page
from flet.messaging.protocol import configure_encode_object_for_msgpack
from flet.messaging.session import Session

from pydei.designer import create_form, create_project, ops
from pydei.studio.canvas_view import CanvasView
from pydei.studio.design_area import build_design_area
from pydei.studio.environment import find_runtime_dir
from pydei.studio.state import StudioState
from pydei.studio.tree import Tree

ENCODE = configure_encode_object_for_msgpack(BaseControl)


class Screen:
    """The canvas and the tree on a real Flet page, with no window."""

    def __init__(self, state):
        self.state, self.compared, self.bytes = state, [], 0
        self.session = Session(SimpleNamespace(pubsubhub=None, send_message=self.send))
        page = self.page = self.session.page
        _context_page.set(page)
        self.send(self.session.get_page_patch())
        self.view = CanvasView()
        self.area = build_design_area(state, None, view=self.view)
        self.tree = Tree(state, None)
        page.add(self.area, self.tree.control)
        patch = self.session.patch_control
        self.session.patch_control = lambda c, *a, **k: (self.compared.append(c), patch(c, *a, **k))
        self.clear()

    def send(self, message):
        self.bytes += len(msgpack.packb(message, default=ENCODE))

    def clear(self):
        self.compared, self.bytes = [], 0

    def unsent(self):
        """What a comparison of everything still finds: the window does not have it."""
        everything = [self.page, *isolated(self.page.views[0], [])]
        found = []
        for _ in range(2):  # Flet sends the style of a button each time: it is in both
            self.clear()
            for control in everything:
                control.update()
            found.append(self.bytes)
        return found[0] - found[1]


def children(control):
    for f in dataclasses.fields(control):
        if f.name in ("_parent", "parent") or f.name.startswith("on_"):
            continue
        value = getattr(control, f.name, None)
        for each in value if isinstance(value, list) else [value]:
            if isinstance(each, ft.BaseControl):
                yield f.name, each


def isolated(control, found):
    if control.is_isolated():
        found.append(control)
    for _, child in children(control):
        isolated(child, found)
    return found


def picture(control):
    """What is drawn, without the identity of the controls."""
    found = {"": type(control).__name__}
    for f in dataclasses.fields(control):
        value = getattr(control, f.name, None)
        # Flet sets `filled` when it sends a field with a color.
        if f.name[0] == "_" or f.name == "filled" or value is None or value == []:
            continue
        if f.name.startswith("on_"):
            found[f.name] = True
        elif isinstance(value, ft.BaseControl):
            found[f.name] = picture(value)
        elif isinstance(value, list):
            found[f.name] = [picture(v) if isinstance(v, ft.BaseControl) else v for v in value]
        else:
            found[f.name] = value
    return found


def difference(one, other, path=""):
    """Where two pictures differ, or None."""
    if type(one) is type(other) is dict:
        for key in one.keys() | other.keys():
            if found := difference(one.get(key), other.get(key), f"{path}.{key}"):
                return found
        return None
    if type(one) is type(other) is list and len(one) == len(other):
        pairs = enumerate(zip(one, other, strict=True))
        return next((d for i, p in pairs if (d := difference(*p, f"{path}[{i}]"))), None)
    return None if one == other else f"{path}: {str(one)[:300]} != {str(other)[:300]}"


def fresh(state):
    """The same form drawn from nothing."""
    listeners, state.listeners = state.listeners, []
    try:
        return picture(build_design_area(state, None)), picture(Tree(state, None)._lines)
    finally:
        state.listeners = listeners


def check(screen):
    area, lines = fresh(screen.state)
    assert difference(picture(screen.area), area) is None
    assert difference(picture(screen.tree._lines), lines) is None
    assert screen.unsent() == 0


@pytest.fixture
def state(tmp_path):
    project = create_project(tmp_path / "app", "app", find_runtime_dir())
    s = StudioState(project)
    s.open_form(project.main_form)
    return s


def fill(state, rows=20):
    """Rows of nine components in the column of the form."""
    column = state.doc.form.children[0]
    for r in range(rows):
        row = ops.add_component(state.doc, "Row", column.id, r)
        for i in range(9):
            kind = ("Label", "TextField", "Button")[i % 3]
            ops.add_component(state.doc, kind, row.id, i)
    state.select(None)
    return column.children


def one_loop(test):
    """Flet needs a running loop to update."""

    @functools.wraps(test)  # pytest reads the names of the fixtures
    def run(*args, **kwargs):
        async def main():
            test(*args, **kwargs)

        asyncio.run(main())

    return run


@one_loop
def test_only_what_changed_is_compared_and_sent(state):
    rows = fill(state)
    screen = Screen(state)
    whole = screen.session.index
    assert len(whole) > 2000
    first, second = rows[0].children[:2]

    def cost(change):
        screen.clear()
        change()
        return len(screen.compared), screen.bytes

    changes = {
        "select": lambda: state.select(first.id),
        "select another": lambda: state.select(second.id),
        "property": lambda: state.apply(ops.set_prop, second.id, "width", 90),
        "property of a container": lambda: state.apply(ops.set_prop, rows[1].id, "spacing", 3),
        "move": lambda: state.apply(ops.move_components, [first.id], rows[5].id, 0),
        "add": lambda: state.apply(ops.add_component, "Label", rows[3].id, 0),
        "delete": lambda: state.apply(ops.remove_components, [second.id]),
        "undo": state.undo,
    }
    for name, change in changes.items():
        compared, size = cost(change)
        assert compared < 12, name
        assert size < 15_000, name
        check(screen)


@one_loop
def test_changes_are_fast(state):
    """RNF-003: 50 ms with 200 components. The limit has room for the slow machines of the CI."""
    rows = fill(state)
    Screen(state)
    took = []
    for i in range(10):
        label = rows[i].children[0]
        for change in (
            lambda label=label: state.select(label.id),
            lambda label=label: state.apply(ops.set_prop, label.id, "width", 90),
            lambda label=label, i=i: state.apply(
                ops.move_components, [label.id], rows[i + 1].id, 0
            ),
        ):
            start = time.perf_counter()
            change()
            took.append(time.perf_counter() - start)
    assert sorted(took)[len(took) // 2] < 0.15


@pytest.mark.parametrize("seed", range(3))
@pytest.mark.parametrize("root", ["Form", "Dialog"])
def test_any_sequence_draws_the_same_as_from_nothing(state, root, seed):
    if root == "Dialog":
        path = create_form(state.project.root / "src" / "forms", "ask", "Dialog")
        state.open_form(path)

    @one_loop
    def go():
        pick = random.Random(seed)
        screen = Screen(state)
        kinds = ["Column", "Row", "Grid", "Stack", "TabView", "Label", "Button", "Select", "Table"]
        kinds += ["Image", "TextField", "CheckBox", "TextArea"]
        values = {
            "expand": True,
            "width": 120,
            "height": 80,
            "disabled": True,
            "visible": False,
            "scroll": True,
            "wrap": True,
            "margin": 5,
            "padding": 4,
            "bgcolor": "#112233",
            "column_span": 3,
            "left": 10,
            "label": "L",
            "title": "T",
            "horizontal_alignment": "stretch",
        }

        def change():
            nodes = list(state.doc.iter_nodes())
            node, other = pick.choice(nodes), pick.choice(nodes)
            what = pick.randrange(10)
            if what < 3:
                state.apply(ops.add_component, pick.choice(kinds), node.id, 0)
            elif what < 5:
                name = pick.choice(sorted(values))
                state.apply(ops.set_prop, node.id, name, pick.choice([values[name], None]))
            elif what == 5:
                state.apply(ops.move_components, [node.id], other.id, 0)
            elif what == 6:
                state.select(node.id)
            elif what == 7:
                state.toggle(node.id)
            elif what == 8:
                pick.choice([state.undo, state.undo, state.redo])()
            elif len(nodes) > 6:
                state.apply(ops.remove_components, [node.id])

        for step in range(60):
            try:
                change()
            except (ops.OperationError, AttributeError, ValueError):
                continue
            try:
                check(screen)
            except AssertionError as error:
                raise AssertionError(f"step {step}: {error}") from None

    go()


@one_loop
def test_the_pages_of_a_tab_view_keep_its_height(state):
    screen = Screen(state)
    column = state.doc.form.children[0]
    tabs = state.apply(ops.add_component, "TabView", column.id, 0)
    state.apply(ops.set_prop, tabs.id, "height", 200)
    check(screen)
    state.select(tabs.children[0].id)
    state.apply(ops.set_prop, column.id, "spacing", 3)
    check(screen)


@one_loop
def test_another_form(state):
    fill(state, 2)
    screen = Screen(state)
    path = state.form_path
    state.save()
    state.new_form("other")
    check(screen)
    state.open_form(path)
    check(screen)
    state.close_form()
    assert screen.view._space.content is None
