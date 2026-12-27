"""Search panel flows without a window (spec 2026-12-13-search-replace)."""

import asyncio
import inspect
import time

from pydei.designer import replace_matches
from pydei.studio import search_panel
from pydei.studio.search_panel import SearchPanel


async def _nothing(match):
    pass


def _groups(panel):
    return [
        (g.controls[0].data, [r.data for r in g.controls[1].controls])
        for g in panel.results.controls
    ]


def _project(tmp_path):
    (tmp_path / "b").mkdir()
    (tmp_path / "b" / "x.py").write_text("foo\nfoo\n", encoding="utf-8")
    (tmp_path / "a.py").write_text("foo\n", encoding="utf-8")
    return tmp_path


def test_search_lists_grouped_results(tmp_path):
    panel = SearchPanel(_project(tmp_path), _nothing)
    asyncio.run(panel.search("foo"))
    groups = _groups(panel)
    assert [name for name, _ in groups] == ["b/x.py", "a.py"]
    assert [len(rows) for _, rows in groups] == [2, 1]
    assert panel.status.value == "3 results in 2 files"


def test_truncated_summary(tmp_path, monkeypatch):
    monkeypatch.setattr(search_panel, "MAX_RESULTS", 2)
    monkeypatch.setattr(search_panel, "search_project", lambda *a, **k: ([], True))
    panel = SearchPanel(tmp_path, _nothing)
    asyncio.run(panel.search("foo"))
    assert panel.status.value == "Showing the first 2 results"


def test_no_results(tmp_path):
    panel = SearchPanel(_project(tmp_path), _nothing)
    asyncio.run(panel.search("nothing-here"))
    assert panel.results.controls == [] and panel.status.value == "No results"


def test_empty_query_clears_without_message(tmp_path):
    panel = SearchPanel(_project(tmp_path), _nothing)

    async def flow():
        await panel.search("foo")
        await panel.search("  ")

    asyncio.run(flow())
    assert panel.results.controls == [] and panel.status.value == ""


def test_invalid_regex_shows_message(tmp_path):
    panel = SearchPanel(_project(tmp_path), _nothing)
    panel.regex.selected = True
    asyncio.run(panel.search("("))
    assert panel.results.controls == []
    assert "missing )" in panel.status.value


def test_options_reach_the_query(tmp_path):
    (tmp_path / "a.py").write_text("Foo\nfoo\n", encoding="utf-8")
    panel = SearchPanel(tmp_path, _nothing)
    panel.case.selected = True
    asyncio.run(panel.search("Foo"))
    assert panel.status.value == "1 results in 1 files"


def test_stale_result_is_dropped(tmp_path, monkeypatch):
    real = search_panel.search_project

    def slow(root, pattern, cancel, **kwargs):
        if pattern.pattern == "slow":
            time.sleep(0.3)
        return real(root, pattern, cancel, **kwargs)

    monkeypatch.setattr(search_panel, "search_project", slow)
    panel = SearchPanel(_project(tmp_path), _nothing)

    async def flow():
        first = asyncio.create_task(panel.search("slow"))
        await asyncio.sleep(0.05)
        await panel.search("foo")
        await first

    asyncio.run(flow())
    assert panel.status.value == "3 results in 2 files"


def test_click_opens_match(tmp_path):
    opened = []

    async def on_open(match):
        opened.append(match)

    panel = SearchPanel(_project(tmp_path), on_open)

    async def flow():
        await panel.search("foo")
        row = panel.results.controls[1].controls[1].controls[0]
        await row.on_click(None)

    asyncio.run(flow())
    assert [(m.path.name, m.line) for m in opened] == [("a.py", 1)]


def test_header_click_collapses_group(tmp_path):
    panel = SearchPanel(_project(tmp_path), _nothing)
    asyncio.run(panel.search("foo"))
    header, body = panel.results.controls[0].controls
    header.on_click(None)
    assert body.visible is False
    header.on_click(None)
    assert body.visible is True


def test_typing_searches_after_pause(tmp_path):
    panel = SearchPanel(_project(tmp_path), _nothing)

    async def flow():
        panel.field.value = "fo"
        panel._on_change(None)
        panel.field.value = "foo"
        panel._on_change(None)
        await asyncio.sleep(0.5)

    asyncio.run(flow())
    assert panel.status.value == "3 results in 2 files"


def test_toggling_an_option_searches_again(tmp_path):
    """Review (task 7): results must follow the options, not show the old ones."""
    (tmp_path / "a.py").write_text("Foo\nfoo\n", encoding="utf-8")
    panel = SearchPanel(tmp_path, _nothing)

    async def flow():
        panel.field.value = "Foo"
        await panel.search("Foo")
        assert panel.status.value == "2 results in 1 files"
        panel.case.on_click(None)
        await asyncio.sleep(0.1)

    asyncio.run(flow())
    assert panel.status.value == "1 results in 1 files"


def test_enter_replaces_the_search_of_the_typing(tmp_path, monkeypatch):
    searches = []

    def count(root, pattern, cancel, **kwargs):
        searches.append(pattern.pattern)
        return [], False

    monkeypatch.setattr(search_panel, "search_project", count)
    panel = SearchPanel(tmp_path, _nothing)

    async def flow():
        panel.field.value = "foo"
        panel._on_change(None)
        result = panel.field.on_submit(None)
        if inspect.iscoroutine(result):  # as Flet does
            await result
        await asyncio.sleep(0.5)

    asyncio.run(flow())
    assert len(searches) == 1


def test_unexpected_error_is_shown(tmp_path, monkeypatch, capsys):
    def broken(root, pattern, cancel, **kwargs):
        raise RuntimeError("no luck")

    monkeypatch.setattr(search_panel, "search_project", broken)
    panel = SearchPanel(tmp_path, _nothing)
    asyncio.run(panel.search("foo"))
    assert "no luck" in panel.status.value
    assert "RuntimeError" in capsys.readouterr().err


# Replace, filters and following the edits (spec 2026-12-26-find-replace)


class FakeEditor:
    """Writes to the disk, as the editor area does with closed files."""

    def __init__(self):
        self.texts, self.failing, self.stale = {}, set(), set()
        self.open = set()

    async def unsaved_texts(self):
        return self.texts

    def is_open(self, path):
        return path in self.open

    async def replace(self, path, matches, template, regex):
        if path.name in self.failing:
            raise PermissionError(f"no access to {path.name}")
        if path.name in self.stale:
            return False
        text = replace_matches(path.read_text("utf-8"), matches, template, regex)
        path.write_text(text, "utf-8")
        return True


def _replacing(tmp_path, monkeypatch, yes=True):
    asked, shown = [], []

    async def ask(page, title, message, *buttons):
        asked.append(message)
        return yes

    monkeypatch.setattr(search_panel, "ask", ask)
    monkeypatch.setattr(search_panel, "show_message", lambda page, text: shown.append(text))
    panel = SearchPanel(_project(tmp_path), _nothing, page=object(), editor=FakeEditor())
    panel.show_replace(True)
    panel.field.value = "foo"
    return panel, asked, shown


def _texts(tmp_path):
    return (tmp_path / "b" / "x.py").read_text("utf-8"), (tmp_path / "a.py").read_text("utf-8")


def _spans(row):
    return [s.text for s in row.content.controls[1].spans]


def _rows(panel):
    return [row for group in panel.results.controls for row in group.controls[1].controls]


def test_preview_shows_the_old_and_the_new_text(tmp_path):
    (tmp_path / "a.py").write_text("    if foo: foo()\n", "utf-8")
    panel = SearchPanel(tmp_path, _nothing)
    asyncio.run(panel.search("foo"))
    assert [_spans(r) for r in _rows(panel)] == [
        ["if ", "foo", "", ": foo()"],
        ["if foo: ", "foo", "", "()"],
    ]
    assert panel.replace_all.visible is False
    panel.show_replace(True)
    panel.replace_field.value = "bar"
    asyncio.run(panel.search("foo"))
    assert _spans(_rows(panel)[0]) == ["if ", "foo", "bar", ": foo()"]


def test_match_far_in_the_line_is_in_sight(tmp_path):
    (tmp_path / "a.py").write_text("a" * 100 + "foo", "utf-8")
    panel = SearchPanel(tmp_path, _nothing)
    asyncio.run(panel.search("foo"))
    before = _spans(_rows(panel)[0])[0]
    assert before.startswith("…") and len(before) < 30


def test_replace_all_asks_and_replaces(tmp_path, monkeypatch):
    panel, asked, shown = _replacing(tmp_path, monkeypatch)
    panel.editor.open = {tmp_path / "a.py"}
    panel.replace_field.value = "bar"
    asyncio.run(panel.on_replace_all(None))
    assert _texts(tmp_path) == ("bar\nbar\n", "bar\n")
    assert len(asked) == 1 and "3 results in 2 files" in asked[0] and "not open: 1" in asked[0]
    assert panel.results.controls == [] and shown == []


def test_replace_all_cancelled(tmp_path, monkeypatch):
    panel, asked, _ = _replacing(tmp_path, monkeypatch, yes=False)
    asyncio.run(panel.on_replace_all(None))
    assert asked and _texts(tmp_path) == ("foo\nfoo\n", "foo\n")


def test_one_result_is_replaced_without_asking(tmp_path, monkeypatch):
    panel, asked, _ = _replacing(tmp_path, monkeypatch)
    panel.replace_field.value = "bar"

    async def flow():
        await panel.search("foo")
        await _rows(panel)[1].content.controls[2].on_click(None)

    asyncio.run(flow())
    assert asked == [] and _texts(tmp_path) == ("foo\nbar\n", "foo\n")


def test_failed_and_changed_files_are_named(tmp_path, monkeypatch):
    panel, _, shown = _replacing(tmp_path, monkeypatch)
    (tmp_path / "c.py").write_text("foo", "utf-8")
    panel.editor.failing, panel.editor.stale = {"x.py"}, {"a.py"}
    asyncio.run(panel.on_replace_all(None))
    assert (tmp_path / "c.py").read_text("utf-8") == ""
    assert len(shown) == 1 and "no access to x.py" in shown[0] and "a.py" in shown[0]


def test_designer_files_have_no_replace(tmp_path, monkeypatch):
    panel, _, _ = _replacing(tmp_path, monkeypatch)
    form = tmp_path / "form.pydeiform"
    form.write_text("foo", "utf-8")
    asyncio.run(panel.on_replace_all(None))
    assert form.read_text("utf-8") == "foo"
    assert _texts(tmp_path) == ("\n\n", "\n")
    assert panel.replace_all.disabled  # only the form's result is left
    assert len(_rows(panel)[0].content.controls) == 2


def test_replace_all_is_off_when_the_list_was_cut(tmp_path, monkeypatch):
    panel, asked, _ = _replacing(tmp_path, monkeypatch)
    real = search_panel.search_project
    monkeypatch.setattr(
        search_panel, "search_project", lambda *a, **k: (real(*a, **k)[0][:1], True)
    )
    asyncio.run(panel.on_replace_all(None))
    assert panel.replace_all.disabled and asked == []


def test_filters_and_unsaved_text(tmp_path, monkeypatch):
    panel, _, _ = _replacing(tmp_path, monkeypatch)
    panel.editor.texts = {tmp_path / "a.py": "foo foo foo"}
    panel.exclude.value = "b/"
    asyncio.run(panel.search("foo"))
    assert panel.status.value == "3 results in 1 files"
    panel.exclude.value, panel.include.value = "", "b/"
    asyncio.run(panel.search("foo"))
    assert panel.status.value == "2 results in 1 files"


def test_refresh_searches_again_and_keeps_what_did_not_change(tmp_path):
    panel = SearchPanel(_project(tmp_path), _nothing)
    panel.field.value = "foo"

    async def flow():
        await panel.search("foo")
        header, _ = panel.results.controls[0].controls
        header.on_click(None)
        before = panel.results.controls
        panel.refresh()
        await asyncio.sleep(0.6)
        assert panel.results.controls is before  # not drawn again
        (tmp_path / "a.py").write_text("foo foo", "utf-8")
        panel.refresh()
        await asyncio.sleep(0.6)

    asyncio.run(flow())
    assert panel.status.value == "4 results in 2 files"
    assert panel.results.controls[0].controls[1].visible is False  # still collapsed
