import asyncio
import threading

from pydei.runtime.events import Event, dispatch, report_error


def test_sync_method_runs_in_worker_thread():
    seen = {}

    def handler(event):
        seen["thread"] = threading.get_ident()

    asyncio.run(dispatch(handler, Event("on_click", None, None), lambda *_: None))
    assert seen["thread"] != threading.get_ident()


def test_async_method_is_awaited():
    seen = []

    async def handler(event):
        await asyncio.sleep(0)
        seen.append(event.name)

    asyncio.run(dispatch(handler, Event("on_click", None, None), lambda *_: None))
    assert seen == ["on_click"]


def test_errors_are_reported_not_raised():
    reported = []

    def boom(event):
        raise ValueError("bad")

    async def aboom(event):
        raise KeyError("k")

    def on_error(name, exc):
        reported.append((name, type(exc)))

    asyncio.run(dispatch(boom, Event("e", None, None), on_error))
    asyncio.run(dispatch(aboom, Event("e", None, None), on_error))
    assert reported == [("boom", ValueError), ("aboom", KeyError)]


def test_report_error_prints_traceback(capsys):
    try:
        raise ValueError("bad")
    except ValueError as exc:
        report_error(None)("on_x", exc)
    assert "ValueError: bad" in capsys.readouterr().err
