import base64
import hashlib
import json

import pytest

from pydei.editor.client import (
    PACKAGE_DIR,
    IntegrityError,
    MonacoPin,
    find_client,
    fingerprint,
    monaco_installed,
    read_pin,
    verify_integrity,
)

PIN = MonacoPin(
    version="0.58.0", integrity="sha512-AAAA", tarball="https://x/monaco-editor-0.58.0.tgz"
)


def _sri(data: bytes) -> str:
    return "sha512-" + base64.b64encode(hashlib.sha512(data).digest()).decode()


def test_read_pin(tmp_path):
    path = tmp_path / "monaco.json"
    path.write_text(json.dumps(PIN.__dict__), encoding="utf-8")
    assert read_pin(path) == PIN


def test_verify_integrity_ok():
    verify_integrity(b"abc", MonacoPin("0.58.0", _sri(b"abc"), "u"))


def test_verify_integrity_mismatch_names_version():
    with pytest.raises(IntegrityError, match="0.58.0"):
        verify_integrity(b"x", MonacoPin("0.58.0", _sri(b"other"), "u"))


def test_monaco_installed_needs_version_and_loader(tmp_path):
    assert not monaco_installed(tmp_path, PIN)
    (tmp_path / "VERSION").write_text("0.58.0", encoding="utf-8")
    assert not monaco_installed(tmp_path, PIN)
    (tmp_path / "vs").mkdir()
    (tmp_path / "vs" / "loader.js").write_text("", encoding="utf-8")
    assert monaco_installed(tmp_path, PIN)
    (tmp_path / "VERSION").write_text("0.57.0", encoding="utf-8")
    assert not monaco_installed(tmp_path, PIN)


def test_fingerprint_changes_with_content_and_ignores_other_files(tmp_path):
    a, b, other = tmp_path / "a.txt", tmp_path / "b.txt", tmp_path / "other.txt"
    a.write_bytes(b"one")
    b.write_bytes(b"two")
    other.write_bytes(b"x")
    first = fingerprint([a, b])
    assert fingerprint([b, a]) == first
    other.write_bytes(b"y")
    assert fingerprint([a, b]) == first
    a.write_bytes(b"onf")
    assert fingerprint([a, b]) != first


def test_find_client(tmp_path):
    assert find_client(tmp_path) is None
    client = tmp_path / "build" / "studio-client"
    client.mkdir(parents=True)
    assert find_client(tmp_path) is None
    (client / "flet.exe").write_bytes(b"")
    assert find_client(tmp_path) == client


def test_pinned_monaco_json_is_valid():
    pin = read_pin(PACKAGE_DIR / "monaco.json")
    assert pin.version == "0.58.0"
    assert pin.integrity.startswith("sha512-")


def test_read_pin_rejects_tarball_of_other_version(tmp_path):
    path = tmp_path / "monaco.json"
    stale = {**PIN.__dict__, "version": "0.59.0", "tarball": "https://x/monaco-editor-0.58.0.tgz"}
    path.write_text(json.dumps(stale), encoding="utf-8")
    with pytest.raises(ValueError, match="0.59.0"):
        read_pin(path)
