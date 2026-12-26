import os
import sys
import tomllib

import pytest

from pydei.designer.environment import (
    SourceResult,
    ensure_runtime_source,
    is_runtime_dir,
    runtime_source_path,
    set_project_python,
    sync_command,
    venv_python,
)
from pydei.designer.project import Project, ProjectError


def line(path: str) -> str:
    return f'pydei-runtime = {{ path = "{path}", editable = true }}'


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "ws" / "examples" / "hello"
    root.mkdir(parents=True)
    return root


def write(root, text: str | bytes) -> None:
    data = text.encode("utf-8") if isinstance(text, str) else text
    (root / "pyproject.toml").write_bytes(data)


def read(root) -> bytes:
    return (root / "pyproject.toml").read_bytes()


def test_is_runtime_dir(tmp_path, runtime):
    assert is_runtime_dir(runtime)
    assert not is_runtime_dir(tmp_path / "missing")
    other = tmp_path / "other"
    other.mkdir()
    (other / "pyproject.toml").write_text('[project]\nname = "flet"\n', encoding="utf-8")
    assert not is_runtime_dir(other)
    (other / "pyproject.toml").write_text("[project\n", encoding="utf-8")
    assert not is_runtime_dir(other)


def test_source_path_relative(project, runtime):
    assert runtime_source_path(project, runtime) == "../../packages/pydei-runtime"


def test_source_path_absolute_on_other_drive(project, runtime, monkeypatch):
    def other_drive(path, start=None):
        raise ValueError("path is on mount 'D:', start on mount 'E:'")

    monkeypatch.setattr(os.path, "relpath", other_drive)
    assert runtime_source_path(project, runtime) == runtime.resolve().as_posix()


def test_ensure_source_appends_table(project, runtime):
    original = '[project]\nname = "hello"\n\n[tool.pydei]\nmain_form = "x"'  # no final newline
    write(project, original)
    assert ensure_runtime_source(project, runtime) is SourceResult.INSERTED
    expected = original + "\n\n[tool.uv.sources]\n" + line("../../packages/pydei-runtime") + "\n"
    assert read(project).decode() == expected

    write(project, original + "\n")
    ensure_runtime_source(project, runtime)
    assert read(project).decode() == expected


def test_ensure_source_inserts_into_existing_table(project, runtime):
    write(project, '[project]\nname = "hello"\n\n[tool.uv.sources]\nother = { path = "x" }\n')
    assert ensure_runtime_source(project, runtime) is SourceResult.INSERTED
    assert read(project).decode() == (
        '[project]\nname = "hello"\n\n[tool.uv.sources]\n'
        + line("../../packages/pydei-runtime")
        + '\nother = { path = "x" }\n'
    )


def test_ensure_source_header_on_last_line(project, runtime):
    write(project, "[tool.uv.sources]")
    assert ensure_runtime_source(project, runtime) is SourceResult.INSERTED
    expected = "[tool.uv.sources]\n" + line("../../packages/pydei-runtime") + "\n"
    assert read(project).decode() == expected


def test_ensure_source_present_is_untouched(project, runtime):
    original = "[tool.uv.sources]\npydei-runtime = { path = '../../packages/pydei-runtime' }\n"
    write(project, original)
    assert ensure_runtime_source(project, runtime) is SourceResult.PRESENT
    assert read(project).decode() == original


def test_ensure_source_fixes_stale_path(project, runtime):
    write(project, "# keep\n[tool.uv.sources]\n" + line("../gone") + "  \nother = 1\n")
    assert ensure_runtime_source(project, runtime) is SourceResult.FIXED
    assert read(project).decode() == (
        "# keep\n[tool.uv.sources]\n" + line("../../packages/pydei-runtime") + "  \nother = 1\n"
    )


@pytest.mark.parametrize(
    "text",
    [
        '[tool.uv.sources]\npydei-runtime = { git = "https://x" }\n',
        '[tool.uv]\nsources = { other = { path = "x" } }\n',
    ],
)
def test_ensure_source_rejects_unknown_shape(project, runtime, text):
    write(project, text)
    with pytest.raises(ProjectError, match="add under \\[tool.uv.sources\\]") as info:
        ensure_runtime_source(project, runtime)
    assert line("../../packages/pydei-runtime") in str(info.value)
    assert read(project).decode() == text


@pytest.mark.parametrize(
    "text",
    [
        # the real header has a comment; a multi-line string looks like a header
        'doc = """\n[tool.uv.sources]\n"""\n\n[tool.uv.sources]  # deps\nother = 1\n',
        # the Studio-shaped line is inside a string; the real entry is invalid
        'doc = """\n' + line("../gone") + '\n"""\n[tool.uv.sources]\npydei-runtime = "x"\n',
    ],
)
def test_ensure_source_never_edits_inside_strings(project, runtime, text):
    write(project, text)
    with pytest.raises(ProjectError, match="add under"):
        ensure_runtime_source(project, runtime)
    assert read(project).decode() == text


def test_ensure_source_invalid_toml(project, runtime):
    write(project, "[project\n")
    with pytest.raises(ProjectError):
        ensure_runtime_source(project, runtime)


def test_ensure_source_preserves_crlf_and_bom(project, runtime):
    write(project, b'\xef\xbb\xbf[project]\r\nname = "hello"\r\n')
    ensure_runtime_source(project, runtime)
    data = read(project)
    assert data.startswith(b"\xef\xbb\xbf")
    assert data.count(b"\n") == data.count(b"\r\n") == 5  # 2 original + blank, header, source

    write(project, b"\xef\xbb\xbf[tool.uv.sources]\r\nother = 1\r\n")
    ensure_runtime_source(project, runtime)
    data = read(project)
    assert data.startswith(b"\xef\xbb\xbf")
    assert data.count(b"\n") == data.count(b"\r\n") == 3


def test_ensure_source_with_spaces_and_accents(tmp_path):
    base = tmp_path / "Meus Projetos" / "Ação"
    runtime = base / "pydei ws" / "pydei-runtime"
    runtime.mkdir(parents=True)
    (runtime / "pyproject.toml").write_text('[project]\nname = "pydei-runtime"\n', "utf-8")
    root = base / "Cadastro Ação"
    root.mkdir()
    write(root, '[project]\nname = "cadastro"\n')
    ensure_runtime_source(root, runtime)
    data = tomllib.loads(read(root).decode())
    path = data["tool"]["uv"]["sources"]["pydei-runtime"]["path"]
    assert (root / path).resolve() == runtime.resolve()


def test_sync_command(tmp_path):
    assert sync_command(Project(tmp_path, "x", tmp_path / "f")) == ["uv", "sync"]
    project = Project(tmp_path, "x", tmp_path / "f", python="3.12")
    assert sync_command(project) == ["uv", "sync", "--python", "3.12"]


def test_venv_python(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    assert venv_python(tmp_path) == tmp_path / ".venv" / "Scripts" / "python.exe"
    monkeypatch.setattr(sys, "platform", "linux")
    assert venv_python(tmp_path) == tmp_path / ".venv" / "bin" / "python"


@pytest.mark.parametrize(
    "before, after",
    [
        ('[tool.pydei]\nmain_form = "f"\n', '[tool.pydei]\npython = "3.13"\nmain_form = "f"\n'),
        (
            '\ufeff# mine\r\n[tool.pydei]\r\npython = "3.12"  # old\r\n[tool.x]\r\npython = 1\r\n',
            '\ufeff# mine\r\n[tool.pydei]\r\npython = "3.13"  # old\r\n[tool.x]\r\npython = 1\r\n',
        ),
        ("[tool.pydei]", '[tool.pydei]\npython = "3.13"\n'),
    ],
)
def test_set_project_python_keeps_the_rest(project, before, after):
    write(project, before)
    set_project_python(project, "3.13")
    assert (project / "pyproject.toml").read_bytes().decode("utf-8") == after


@pytest.mark.parametrize("text", ["[tool\n", 'tool.pydei = { main_form = "f" }\n'])
def test_set_project_python_refuses_unsafe_edits(project, text):
    write(project, text)
    with pytest.raises(ProjectError):
        set_project_python(project, "3.13")
    assert (project / "pyproject.toml").read_text(encoding="utf-8") == text


def test_set_project_python_checks_the_result(project):
    text = 'x = """\n[tool.pydei]\n"""\n[tool.pydei]\nmain_form = "f"\n'  # a header inside a string
    write(project, text)
    with pytest.raises(ProjectError):
        set_project_python(project, "3.13")
    assert (project / "pyproject.toml").read_text(encoding="utf-8") == text
