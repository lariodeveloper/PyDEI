"""What Run and Debug start: a file or a named configuration of the project. No Flet here."""

import json
from pathlib import Path

from pydei.designer import (
    RunConfig,
    check_run_configs,
    load_run_configs,
    save_run_configs,
    split_args,
)

from .preferences import Preferences
from .runner import AppRunner

Target = Path | RunConfig
Values = dict[str, dict[str, str]]  # configuration -> its local variables -> value


def _parse_values(text: str) -> Values:
    try:
        saved = {name: dict(values) for name, values in json.loads(text).items()}
    except (ValueError, TypeError, AttributeError):
        return {}
    good = all(isinstance(v, str) for values in saved.values() for v in values.values())
    return saved if good else {}


class RunTargets:
    def __init__(self, root: Path, prefs: Preferences) -> None:
        self.root = root
        self.main_script = root / "src" / "main.py"
        self.configs: list[RunConfig] = []
        self._prefs = prefs
        self.values = _parse_values(prefs.get(f"run_env:{root}") or "{}")
        self._chosen = prefs.get(f"run_target:{root}") or ""

    def reload(self) -> None:
        """Read the project's configurations; on a ProjectError the ones from before stay."""
        self.configs = load_run_configs(self.root)

    def _key(self, target: Target) -> str:
        if isinstance(target, RunConfig):
            return f"config:{target.name}"
        return f"file:{target.relative_to(self.root).as_posix()}"

    def choose(self, target: Target) -> None:
        self._remember(self._key(target))

    def moved(self, old: Path, new: Path) -> None:
        """Follow a renamed file."""
        if self._chosen == self._key(old):
            self.choose(new)

    def _remember(self, key: str) -> None:
        self._chosen = key
        self._prefs.set(f"run_target:{self.root}", key)

    def current(self, scripts: list[Path]) -> Target:
        """The last choice, or src/main.py when it is gone."""
        found = (t for t in (*self.configs, *scripts) if self._key(t) == self._chosen)
        return next(found, self.main_script)

    def save(self, configs: list[RunConfig], values: Values, renamed: dict[str, str]) -> None:
        """Raises ProjectError or OSError, with nothing saved."""
        check_run_configs(configs)
        save_run_configs(self.root, configs)
        self.configs, self.values = list(configs), values
        self._prefs.set(f"run_env:{self.root}", json.dumps(values))
        kind, _, name = self._chosen.partition(":")
        if kind == "config" and name in renamed:
            self._remember(f"config:{renamed[name]}")

    def apply(self, runner: AppRunner, target: Target) -> list[str]:
        """Set what the runner starts; returns the variables with no value on this computer."""
        if isinstance(target, Path):
            target = RunConfig("", file=target.relative_to(self.root).as_posix())
        local = self.values.get(target.name, {})
        runner.script = target.file
        runner.args = split_args(target.args)
        runner.env = target.env | {k: local[k] for k in target.local_env if k in local}
        runner.folder = self.root / target.folder if target.folder else None
        return [k for k in target.local_env if k not in local]
