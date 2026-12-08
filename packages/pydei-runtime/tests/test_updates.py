import asyncio
import threading

from pydei.runtime import updates


class ClosedPageControl:
    """A control whose window was closed: Flet raises when it is updated."""

    page = object()

    def update(self) -> None:
        raise RuntimeError("An attempt to fetch destroyed session.")


def test_update_after_window_closed_is_ignored():
    loop = asyncio.new_event_loop()
    errors = []
    loop.set_exception_handler(lambda loop, context: errors.append(context))
    updates.set_loop(loop)
    try:
        worker = threading.Thread(target=updates.request_update, args=(ClosedPageControl(),))
        worker.start()
        worker.join()
        loop.run_until_complete(asyncio.sleep(0.05))
    finally:
        updates.set_loop(None)
        loop.close()
    assert errors == []
