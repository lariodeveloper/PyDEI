import tomllib

import pytest

from pydei.designer import (
    ProjectError,
    RunConfig,
    check_run_configs,
    load_run_configs,
    save_run_configs,
    split_args,
)

BASE = """\
[project]
name = "app"

[tool.pydei]
main_form = "x.pydeiform"  # mine

# where uv finds it
[tool.uv.sources]
a = { path = "a" }
"""
DEMO = RunConfig("Demo", args='--name "Ana Lu" C:\\x', env={"DEBUG": "1"}, local_env=("KEY",))
TOOL = RunConfig("Tool", file="tools/t.py", folder="data")


def write(root, text: str) -> None:
    (root / "pyproject.toml").write_bytes(text.encode("utf-8"))


def read(root) -> str:
    return (root / "pyproject.toml").read_bytes().decode("utf-8")


def test_nothing_saved(tmp_path):
    write(tmp_path, BASE)
    assert load_run_configs(tmp_path) == []


@pytest.mark.parametrize("nl", ["\n", "\r\n"])
def test_save_adds_and_keeps_the_rest(tmp_path, nl):
    base = BASE.replace("\n", nl)
    write(tmp_path, base)
    save_run_configs(tmp_path, [DEMO, TOOL])
    assert load_run_configs(tmp_path) == [DEMO, TOOL]
    text = read(tmp_path)
    assert text.startswith(base)
    assert text.count("\n") == text.count(nl)
    assert text[len(base) :].replace(nl, "\n") == (
        '\n[[tool.pydei.run]]\nname = "Demo"\nfile = "src/main.py"\n'
        'args = "--name \\"Ana Lu\\" C:\\\\x"\nenv = { DEBUG = "1" }\nlocal_env = ["KEY"]\n'
        '\n[[tool.pydei.run]]\nname = "Tool"\nfile = "tools/t.py"\nfolder = "data"\n'
    )


def test_save_replaces_in_place(tmp_path):
    before, after = BASE.split("# where")
    blocks = (
        '[[tool.pydei.run]]\nname = "Old"\n# gone\n[tool.pydei.run.env]\nA = "1"\n\n'
        '[[tool.pydei.run]] # two\nname = "Older"\n\n'
    )
    write(tmp_path, before + blocks + "# where" + after)
    save_run_configs(tmp_path, [TOOL])
    assert load_run_configs(tmp_path) == [TOOL]
    text = read(tmp_path)
    assert text.startswith(before + "[[tool.pydei.run]]\n")
    assert text.endswith('folder = "data"\n\n# where' + after)
    save_run_configs(tmp_path, [])
    assert tomllib.loads(read(tmp_path)) == tomllib.loads(BASE)


def test_unchanged_configs_are_not_rewritten(tmp_path):
    text = BASE + '\n[[tool.pydei.run]]\n# my note\nname = "Demo"'
    write(tmp_path, text)
    save_run_configs(tmp_path, load_run_configs(tmp_path))
    assert read(tmp_path) == text


def test_file_without_a_last_newline(tmp_path):
    write(tmp_path, "[tool.pydei]")
    save_run_configs(tmp_path, [TOOL])
    assert load_run_configs(tmp_path) == [TOOL]


def test_special_characters_survive(tmp_path):
    write(tmp_path, BASE)
    odd = RunConfig('"Ação" \x7f\t', env={"A.B": 'x"\\\n', "Ç": "é"})
    save_run_configs(tmp_path, [odd])
    assert load_run_configs(tmp_path) == [odd]


@pytest.mark.parametrize(
    "text",
    [
        '[tool.pydei]\nrun = [{ name = "a" }]\n',
        '[tool.pydei]\nnote = """\n[[tool.pydei.run]]\nkept"""\n',
    ],
)
def test_unsafe_edits_are_refused(tmp_path, text):
    write(tmp_path, text)
    with pytest.raises(ProjectError, match="safely"):
        save_run_configs(tmp_path, [TOOL])
    assert read(tmp_path) == text


@pytest.mark.parametrize(
    "body",
    [
        "run = 1",
        "run = [1]",
        "run = [{}]",
        'run = [{ name = "a", args = 1 }]',
        'run = [{ name = "a", env = 1 }]',
        'run = [{ name = "a", env = { A = 1 } }]',
        'run = [{ name = "a", local_env = "A" }]',
        'run = [{ name = "a", local_env = [1] }]',
    ],
)
def test_wrong_types(tmp_path, body):
    write(tmp_path, f"[tool.pydei]\n{body}\n")
    with pytest.raises(ProjectError, match="tool.pydei.run"):
        load_run_configs(tmp_path)


@pytest.mark.parametrize(
    ("configs", "message"),
    [
        ([RunConfig(" ")], "name"),
        ([RunConfig("a"), RunConfig("a")], "a"),
        ([RunConfig("a", file="")], "file"),
        ([RunConfig("a", args='"x')], "quot"),
        ([RunConfig("a", env={"": "1"})], "variable"),
        ([RunConfig("a", env={"A=B": "1"})], "A=B"),
        ([RunConfig("a", env={"KEY": "1"}, local_env=("key",))], "key"),
    ],
)
def test_check(configs, message):
    with pytest.raises(ProjectError, match=message):
        check_run_configs(configs)


def test_check_accepts_good_ones():
    check_run_configs([DEMO, TOOL])


def test_split_args():
    assert split_args(r'--demo 5 "C:\my files\a.txt" C:\b # it\'s ""') == [
        *("--demo", "5", r"C:\my files\a.txt", r"C:\b", "#", r"it\'s", ""),
    ]
    assert split_args("") == []
    with pytest.raises(ProjectError):
        split_args('"open')


def test_tables_without_blank_lines(tmp_path):
    write(tmp_path, '[[tool.pydei.run]]\nname = "a"\n[tool.pydei]\npython = "3.14"\n')
    save_run_configs(tmp_path, [RunConfig("b")])
    assert read(tmp_path) == (
        '[[tool.pydei.run]]\nname = "b"\nfile = "src/main.py"\n\n[tool.pydei]\npython = "3.14"\n'
    )
