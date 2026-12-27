"""The part of scripts/build_client.py that touches the client in use."""

import http.client
import importlib.util
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[3] / "scripts" / "build_client.py"
spec = importlib.util.spec_from_file_location("build_client", SCRIPT)
build_client = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_client)


def _folder(path: Path, text: str) -> Path:
    path.mkdir()
    (path / "flet.exe").write_text(text)
    return path


def test_replace_folder(tmp_path):
    out, new = _folder(tmp_path / "client", "old"), _folder(tmp_path / "client.new", "new")
    build_client.replace_folder(out)  # only a check
    assert (out / "flet.exe").read_text() == "old"
    build_client.replace_folder(out, new)
    assert (out / "flet.exe").read_text() == "new"
    assert [p.name for p in tmp_path.iterdir()] == ["client"]


@pytest.mark.skipif(sys.platform != "win32", reason="only Windows locks files in use")
def test_a_client_in_use_stays_whole(tmp_path):
    out, new = _folder(tmp_path / "client", "old"), _folder(tmp_path / "client.new", "new")
    with (out / "flet.exe").open(), pytest.raises(OSError):
        build_client.replace_folder(out, new)
    assert (out / "flet.exe").read_text() == "old"


def test_a_cut_download_is_an_error_message(tmp_path, monkeypatch, capsys):
    def cut(pin, folder):
        raise http.client.IncompleteRead(b"")

    monkeypatch.setattr(build_client, "monaco_installed", lambda folder, pin: False)
    monkeypatch.setattr(build_client, "install_monaco", cut)
    assert build_client.main([]) == 1
    assert capsys.readouterr().err.startswith("error: ")
