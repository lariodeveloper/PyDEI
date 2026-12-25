"""Named ways to run the app, kept in [[tool.pydei.run]] of the project's pyproject.toml."""

import json
import re
import shlex
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from .environment import _read_config
from .project import ProjectError

_TABLE = re.compile(r"[ \t]*\[")
_RUN_TABLE = re.compile(r"[ \t]*\[{1,2}tool\.pydei\.run[\].]")
_BARE_KEY = re.compile(r"[A-Za-z0-9_-]+")


@dataclass(frozen=True)
class RunConfig:
    name: str
    file: str = "src/main.py"  # from the project's folder, always with /
    args: str = ""
    folder: str = ""  # the working folder, from the project's folder
    env: dict[str, str] = field(default_factory=dict)
    local_env: tuple[str, ...] = ()  # variables whose value isn't in the project


def split_args(text: str) -> list[str]:
    """Double quotes join words; a backslash is just a character, for Windows paths."""
    lexer = shlex.shlex(text, posix=True)
    lexer.whitespace_split = True
    lexer.commenters = lexer.escape = ""
    lexer.quotes = '"'
    try:
        return list(lexer)
    except ValueError as exc:
        raise ProjectError("Close the quotes in the arguments") from exc


def check_run_configs(configs: Sequence[RunConfig]) -> None:
    """Raise ProjectError for the first thing that would not work."""
    names = set()
    for config in configs:
        name = config.name
        if not name.strip():
            raise ProjectError("Every configuration needs a name")
        if name in names:
            raise ProjectError(f"Two configurations are named {name}")
        names.add(name)
        if not config.file:
            raise ProjectError(f"{name}: choose a file")
        try:
            split_args(config.args)
        except ProjectError as exc:
            raise ProjectError(f"{name}: {exc}") from exc
        variables = set()
        for variable in (*config.env, *config.local_env):
            if not variable:
                raise ProjectError(f"{name}: a variable has no name")
            if "=" in variable or "\0" in variable:
                raise ProjectError(f"{name}: {variable} is not a valid variable name")
            if variable.upper() in variables:  # Windows ignores the case
                raise ProjectError(f"{name}: the variable {variable} is there twice")
            variables.add(variable.upper())


def _parse(data: object) -> RunConfig:
    def texts(values: object, kind: type) -> bool:
        return isinstance(values, kind) and all(
            isinstance(v, str) for v in (values.values() if isinstance(values, dict) else values)
        )

    if not isinstance(data, dict) or "name" not in data:
        raise ProjectError("Each [[tool.pydei.run]] needs a name")
    plain = {key: data[key] for key in ("name", "file", "args", "folder") if key in data}
    env, local = data.get("env", {}), data.get("local_env", [])
    if not (texts(plain, dict) and texts(env, dict) and texts(local, list)):
        raise ProjectError("[[tool.pydei.run]] has a value that is not a text")
    return RunConfig(**plain, env=env, local_env=tuple(local))


def _configs(config: dict) -> list[RunConfig]:
    runs = config.get("tool", {}).get("pydei", {}).get("run", [])
    if not isinstance(runs, list):
        raise ProjectError("tool.pydei.run must be a list of tables: [[tool.pydei.run]]")
    return [_parse(run) for run in runs]


def load_run_configs(root: Path) -> list[RunConfig]:
    return _configs(_read_config(root / "pyproject.toml")[3])


def _text(value: str) -> str:
    # a JSON string is a TOML one, except for DEL
    return json.dumps(value, ensure_ascii=False).replace("\x7f", "\\u007f")


def _table(config: RunConfig) -> dict:
    """What goes to the file: nothing empty."""
    table = {
        "name": config.name,
        "file": config.file,
        "args": config.args,
        "folder": config.folder,
        "env": config.env,
        "local_env": list(config.local_env),
    }
    return {key: value for key, value in table.items() if value}


def _toml(value: str | list | dict) -> str:
    if isinstance(value, str):
        return _text(value)
    if isinstance(value, list):
        return f"[{', '.join(map(_text, value))}]"
    keys = ((k if _BARE_KEY.fullmatch(k) else _text(k), _text(v)) for k, v in value.items())
    return f"{{ {', '.join(f'{k} = {v}' for k, v in keys)} }}"


def _without_runs(text: str) -> tuple[str, str]:
    """The text before and after the first run table, without any run table.

    Comments and blank lines right above the next table belong to it, so they stay.
    """
    before, after, loose = [], [], []
    kept = before
    in_run = False
    for line in text.splitlines(keepends=True):
        if _TABLE.match(line):
            in_run = _RUN_TABLE.match(line) is not None
            if in_run:
                kept = after
            else:
                kept += loose
            loose = []
        if not in_run:
            kept.append(line)
        elif not line.strip() or line.lstrip().startswith("#"):
            loose.append(line)
        else:
            loose = []
    return "".join(before), "".join(after + loose)


def save_run_configs(root: Path, configs: Sequence[RunConfig]) -> None:
    """Write the [[tool.pydei.run]] tables, touching nothing else; nothing when they are equal."""
    file = root / "pyproject.toml"
    bom, text, nl, data = _read_config(file)
    if _configs(data) == list(configs):
        return
    before, after = _without_runs(text)
    tables = [_table(config) for config in configs]
    blocks = [
        nl.join(["[[tool.pydei.run]]", *(f"{k} = {_toml(v)}" for k, v in table.items()), ""])
        for table in tables
    ]
    if blocks:
        if before and not before.endswith("\n"):
            before += nl
        if before.strip() and not before.endswith(nl * 2):
            before += nl
        if after and not after.startswith(("\n", "\r\n")):
            after = nl + after
    text = before + nl.join(blocks) + after
    section = data["tool"]["pydei"]
    section.pop("run", None)
    if tables:
        section["run"] = tables
    # The scan sees lines, not TOML: make sure the edit landed in the real tables.
    try:
        safe = tomllib.loads(text) == data
    except tomllib.TOMLDecodeError:
        safe = False
    if not safe:
        raise ProjectError("Cannot update pyproject.toml safely; edit [[tool.pydei.run]] by hand")
    file.write_bytes(bom + text.encode("utf-8"))
