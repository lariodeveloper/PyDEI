from pydei.editor.client import MonacoPin
from pydei.studio import strings
from pydei.studio.client import configure_client

PIN = MonacoPin("0.58.0", "sha512-x", "u")


def _client(root):
    client = root / "build" / "studio-client"
    client.mkdir(parents=True)
    (client / "flet.exe").write_bytes(b"")
    return client


def _monaco(root):
    monaco = root / "monaco"
    (monaco / "vs").mkdir(parents=True)
    (monaco / "vs" / "loader.js").write_text("", encoding="utf-8")
    (monaco / "VERSION").write_text("0.58.0", encoding="utf-8")
    return monaco


def test_sets_view_path_when_client_exists(tmp_path):
    env, client = {}, _client(tmp_path)
    assert configure_client(env, tmp_path, tmp_path, _monaco(tmp_path), PIN) is None
    assert env["FLET_VIEW_PATH"] == str(client)


def test_warns_when_client_missing(tmp_path):
    env = {}
    warning = configure_client(env, tmp_path, tmp_path, _monaco(tmp_path), PIN)
    assert warning == strings.CLIENT_MISSING
    assert "FLET_VIEW_PATH" not in env


def test_warns_when_monaco_missing(tmp_path):
    _client(tmp_path)
    warning = configure_client({}, tmp_path, tmp_path, tmp_path / "nothing", PIN)
    assert warning == strings.MONACO_MISSING


def test_warns_when_cwd_build_windows_shadows_client(tmp_path):
    _client(tmp_path)
    cwd = tmp_path / "project"
    (cwd / "build" / "windows").mkdir(parents=True)
    (cwd / "build" / "windows" / "app.exe").write_bytes(b"")
    warning = configure_client({}, tmp_path, cwd, _monaco(tmp_path), PIN)
    assert warning == strings.CLIENT_SHADOWED


def test_warns_when_pin_file_is_invalid(tmp_path, monkeypatch):
    import pydei.studio.client as module

    def broken(_path):
        raise ValueError("tarball is not Monaco 0.59.0")

    monkeypatch.setattr(module, "read_pin", broken)
    _client(tmp_path)
    assert configure_client({}, tmp_path, tmp_path, _monaco(tmp_path)) == strings.MONACO_MISSING
