"""Search panel flows without a window (spec 2026-12-13-search-replace)."""

import asyncio
import inspect
import time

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
    monkeypatch.setattr(search_panel, "search_project", lambda root, pattern, cancel: ([], True))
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

    def slow(root, pattern, cancel):
        if pattern.pattern == "slow":
            time.sleep(0.3)
        return real(root, pattern, cancel)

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

    def count(root, pattern, cancel):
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
    def broken(root, pattern, cancel):
        raise RuntimeError("no luck")

    monkeypatch.setattr(search_panel, "search_project", broken)
    panel = SearchPanel(tmp_path, _nothing)
    asyncio.run(panel.search("foo"))
    assert "no luck" in panel.status.value
    assert "RuntimeError" in capsys.readouterr().err
