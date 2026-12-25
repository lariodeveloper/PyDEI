from pydei.studio import clicks
from pydei.studio.clicks import DoubleClick


def test_two_quick_clicks_on_the_same_thing(monkeypatch):
    now = 10.0
    monkeypatch.setattr(clicks.time, "monotonic", lambda: now)
    double = DoubleClick()
    assert not double.again("a")
    now += 0.2
    assert double.again("a")
    now += 0.2
    assert not double.again("a")  # the third one starts again
    now += 0.2
    assert not double.again("b")
    now += 0.5
    assert not double.again("b")  # too slow
