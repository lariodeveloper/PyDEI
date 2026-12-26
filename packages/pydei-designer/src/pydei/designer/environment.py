"""The project's Python environment: runtime source, uv command and interpreter (no Flet)."""

import copy
import enum
import os
import re
import sys
import tomllib
from pathlib import Path

from .project import Project, ProjectError

RUNTIME_PACKAGE = "pydei-runtime"
_BOM = b"\xef\xbb\xbf"
_STUDIO_LINE = re.compile(
    r'^pydei-runtime\s*=\s*\{\s*path\s*=\s*"([^"]*)"\s*,\s*editable\s*=\s*true\s*\}[ \t]*\r?$',
    re.MULTILINE,
)
_PYDEI_HEADER = re.compile(r"^\[tool\.pydei\][^\n]*\n?", re.MULTILINE)
_SOURCES_HEADER = re.compile(r"^\[tool\.uv\.sources\][ \t]*\r?$", re.MULTILINE)


class SourceResult(enum.StrEnum):
    INSERTED = "inserted"
    PRESENT = "present"
    FIXED = "fixed"


def is_runtime_dir(path: Path) -> bool:
    try:
        data = tomllib.loads((path / "pyproject.toml").read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
        return False
    return data.get("project", {}).get("name") == RUNTIME_PACKAGE


def runtime_source_path(root: Path, runtime_dir: Path) -> str:
    """Path to the runtime as written in pyproject.toml: relative if possible, always with /."""
    try:
        return Path(os.path.relpath(runtime_dir.resolve(), root.resolve())).as_posix()
    except ValueError:  # different drives on Windows
        return runtime_dir.resolve().as_posix()


def _line(root: Path, runtime_dir: Path) -> str:
    path = runtime_source_path(root, runtime_dir)
    return f'{RUNTIME_PACKAGE} = {{ path = "{path}", editable = true }}'


def _read_config(file: Path) -> tuple[bytes, str, str, dict]:
    """(BOM, text, line ending, parsed data) of a pyproject.toml."""
    data = file.read_bytes()
    bom = _BOM if data.startswith(_BOM) else b""
    text = data[len(bom) :].decode("utf-8")
    nl = "\r\n" if "\r\n" in text else "\n"
    try:
        config = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise ProjectError(f"Invalid pyproject.toml: {exc}") from exc
    return bom, text, nl, config


def set_project_python(root: Path, version: str) -> None:
    """Write `python` in [tool.pydei], touching nothing else."""
    _set_text(root, "python", version)


def set_main_form(root: Path, path: str) -> None:
    """Write `main_form` in [tool.pydei], touching nothing else. `path` is from the project's
    folder, with /."""
    _set_text(root, "main_form", path)


def _set_text(root: Path, key: str, value: str) -> None:
    file = root / "pyproject.toml"
    bom, text, nl, config = _read_config(file)
    line = f'{key} = "{value}"'
    # what comes after a plain text, such as a comment, stays
    found = rf"""^{key}[ \t]*=[ \t]*("[^"\n]*"|'[^'\n]*'|[^\r\n]*)"""
    header = _PYDEI_HEADER.search(text)
    if header is not None:
        head, body = text[: header.end()], text[header.end() :]
        table = re.search(r"^\[", body, re.MULTILINE)
        rest = body[table.start() :] if table else ""
        body = body[: len(body) - len(rest)]
        body, replaced = re.subn(found, lambda m: line, body, count=1, flags=re.MULTILINE)
        if not replaced:
            body = ("" if head.endswith("\n") else nl) + line + nl + body
        text = head + body + rest
    # The regexes see text, not TOML: make sure the edit landed in the real table.
    config.setdefault("tool", {}).setdefault("pydei", {})[key] = value
    try:
        safe = tomllib.loads(text) == config
    except tomllib.TOMLDecodeError:
        safe = False
    if not safe:
        raise ProjectError(f"Cannot update pyproject.toml safely; set under [tool.pydei]: {line}")
    file.write_bytes(bom + text.encode("utf-8"))


def ensure_runtime_source(root: Path, runtime_dir: Path) -> SourceResult:
    """Make [tool.uv.sources] point pydei-runtime at `runtime_dir`, touching nothing else."""
    file = root / "pyproject.toml"
    bom, text, nl, config = _read_config(file)
    line = _line(root, runtime_dir)
    unsafe = ProjectError(
        f"Cannot update pyproject.toml safely; add under [tool.uv.sources]: {line}"
    )
    sources = config.get("tool", {}).get("uv", {}).get("sources")

    if sources is None:
        if text and not text.endswith("\n"):
            text += nl
        text += f"{nl}[tool.uv.sources]{nl}{line}{nl}"
        result = SourceResult.INSERTED
    elif RUNTIME_PACKAGE in sources:
        entry = sources[RUNTIME_PACKAGE]
        if isinstance(entry, dict) and is_runtime_dir(root / str(entry.get("path", ""))):
            return SourceResult.PRESENT
        matches = list(_STUDIO_LINE.finditer(text))
        if len(matches) != 1:
            raise unsafe
        start, end = matches[0].span(1)
        text = text[:start] + runtime_source_path(root, runtime_dir) + text[end:]
        result = SourceResult.FIXED
    else:
        headers = list(_SOURCES_HEADER.finditer(text))
        if len(headers) != 1:
            raise unsafe
        at = headers[0].end()
        if at == len(text):  # the header is the last line, with no newline
            text += nl
        at += 1  # after the header's "\n"
        text = text[:at] + line + nl + text[at:]
        result = SourceResult.INSERTED

    # The regexes see text, not TOML: make sure the edit landed in the real table.
    expected = copy.deepcopy(config)
    expected_sources = (
        expected.setdefault("tool", {}).setdefault("uv", {}).setdefault("sources", {})
    )
    path = runtime_source_path(root, runtime_dir)
    expected_sources[RUNTIME_PACKAGE] = {"path": path, "editable": True}
    if tomllib.loads(text) != expected:
        raise unsafe
    file.write_bytes(bom + text.encode("utf-8"))
    return result


def sync_command(project: Project) -> list[str]:
    command = ["uv", "sync"]
    if project.python:
        command += ["--python", project.python]
    return command


def venv_python(root: Path) -> Path:
    if sys.platform == "win32":
        return root / ".venv" / "Scripts" / "python.exe"
    return root / ".venv" / "bin" / "python"
