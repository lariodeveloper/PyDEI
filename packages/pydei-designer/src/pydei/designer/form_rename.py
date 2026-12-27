"""Rename a form with everything in the project that names it (spec 2026-12-26-rename-forms)."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass, replace
from pathlib import Path

import parso

from pydei.core import FormDocument, load_form, save_form

from . import ops
from .code import CodeEditError, NameEdit, apply_edits, form_methods, plan_rename, read_code
from .codegen import ui_path, user_path, write_ui_module
from .environment import set_main_form
from .files import Entry, form_files, list_tree
from .names import default_handler_name, ui_class_name, user_class_name
from .project import Project, ProjectError, check_form_name
from .run_config import load_run_configs, save_run_configs


@dataclass(frozen=True)
class FileEdits:
    path: Path
    text: str
    edits: list[NameEdit]


@dataclass(frozen=True)
class FormRename:
    old: Path  # the .pydeiform files
    new: Path
    methods: dict[str, str]  # event methods of the form itself
    files: list[FileEdits]
    config: bool  # pyproject.toml changes too
    views: list[Path]  # the forms with a FormView that shows it


def _python_files(entries: tuple[Entry, ...] | list[Entry]) -> Iterator[Path]:
    for entry in entries:
        if entry.is_dir:
            yield from _python_files(entry.children)
        elif entry.path.suffix == ".py" and not entry.generated:
            yield entry.path


def _walk(node, kinds: tuple[str, ...]) -> Iterator:
    if node.type in kinds:
        yield node
    for child in getattr(node, "children", ()):
        yield from _walk(child, kinds)


def _chain(name) -> list:
    """The names of `a.b.c` up to `name`, which is `c`; [] when it starts with a call or so."""
    names = [name]
    while (dot := names[0].get_previous_leaf()) is not None and dot.value == ".":
        before = dot.get_previous_leaf()
        if before is None or before.type != "name":
            return []
        names.insert(0, before)
    return names


class _Names:
    """What a file knows of the form: its two modules and two classes."""

    def __init__(self, project: Project, path: Path, old: Path, new: Path) -> None:
        self.folders = [project.root / "src", project.root]
        self.path = path
        self.modules = {
            old.with_suffix(""): new.stem,
            old.with_name(f"{old.stem}_ui"): f"{new.stem}_ui",
        }
        self.classes = {
            user_class_name(old.stem): user_class_name(new.stem),
            ui_class_name(old.stem): ui_class_name(new.stem),
        }
        self.edits: dict[tuple[int, int], NameEdit] = {}
        self.plain: dict[str, str] = {}  # names of the file that change everywhere
        self.bound: set[tuple[str, ...]] = set()  # how the file reaches a module

    def _module(self, names: list, level: int) -> str | None:
        """The new name of the module these names import, if it is one of the form's."""
        parts = [n.value for n in names]
        folders = [self.path.parents[level - 1]] if level else self.folders
        found = (self.modules.get(folder.joinpath(*parts)) for folder in folders)
        return next((name for name in found if name), None)

    def _edit(self, name, new: str) -> None:
        line, column = name.start_pos
        self.edits[line, column] = NameEdit(line, column + 1, name.value, new)

    def _import_name(self, node) -> None:
        for names, defined in zip(node.get_paths(), node.get_defined_names(), strict=True):
            new = self._module(names, 0)
            if new is None:
                continue
            self._edit(names[-1], new)
            if defined is not names[0]:  # import forms.main_window as w
                self.bound.add((defined.value,))
            else:
                self.bound.add(tuple(n.value for n in names))
                if len(names) == 1:
                    self.plain[names[0].value] = new

    def _import_from(self, node) -> None:
        source = node.get_from_names()
        new = self._module(source, node.level) if source else None
        if new is not None:
            self._edit(source[-1], new)
        if node.is_star_import():
            if new is not None:
                self.plain |= self.classes
            return
        for path, defined in zip(node.get_paths(), node.get_defined_names(), strict=True):
            name = path[-1]
            if new is not None:
                changed = self.classes.get(name.value)
                if changed and defined is name:
                    self.plain[name.value] = changed
            else:
                changed = self._module(path, node.level)
                if changed:
                    self.bound.add((defined.value,))
                    if defined is name:
                        self.plain[name.value] = changed
            if changed:
                self._edit(name, changed)

    def find(self, text: str) -> list[NameEdit]:
        module = parso.parse(text)
        for node in _walk(module, ("import_name", "import_from")):
            (self._import_name if node.type == "import_name" else self._import_from)(node)
        if self.path == next(iter(self.modules)).with_suffix(".py"):
            mine = {c.name.value for c in module.iter_classdefs()}
            self.plain |= {old: new for old, new in self.classes.items() if old in mine}
        used = set()
        imported = {
            leaf.start_pos
            for node in _walk(module, ("import_name", "import_from"))
            for leaf in _walk(node, ("name",))
        }
        for name in _walk(module, ("name",)):
            if name.start_pos in imported:
                used.add(name.value)
                continue
            chain = _chain(name)
            values = tuple(n.value for n in chain)
            if len(chain) == 1:
                following = name.get_next_leaf()
                if name.parent.type == "argument" and following.value == "=":
                    continue  # a keyword argument
                used.add(name.value)
                if name.value in self.plain:
                    self._edit(name, self.plain[name.value])
            elif values in self.bound:  # forms.main_window
                self._edit(name, self._module(chain, 0))
            elif values[:-1] in self.bound and name.value in self.classes:
                self._edit(name, self.classes[name.value])
        for new in self.plain.values():
            if new in used:
                raise CodeEditError(f"{self.path.name} already uses the name {new}")
        return [self.edits[at] for at in sorted(self.edits)]


def form_name_edits(
    project: Project, path: Path, old: Path, new: Path, text: str
) -> list[NameEdit]:
    """What `text`, the code of `path`, has to change to use the form `new`, not `old`."""
    return _Names(project, path, old, new).find(text)


def _key(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def _mentions(path: Path, texts: Mapping[Path, str], name: str) -> str | None:
    """The text of the file, or None if it does not have the name."""
    if path in texts:
        text = texts[path]
    else:
        if name.encode() not in path.read_bytes():
            return None
        text = read_code(path)
    return text if name in text else None


def plan_form_rename(
    project: Project,
    form_path: Path,
    new_name: str,
    texts: Mapping[Path, str] | None = None,
    doc: FormDocument | None = None,
) -> FormRename:
    """What renaming the form changes; nothing is written. `texts` and `doc` are the
    files and the form not saved yet.
    Raises ProjectError, CodeEditError, FormError or OSError when it cannot be done."""
    check_form_name(form_path.parent, new_name)
    old, new = form_path, form_path.with_name(f"{new_name}.pydeiform")
    doc = doc or load_form(old)[0]
    user, texts = user_path(old), texts or {}
    files, methods = [], {}
    for path in _python_files(list_tree(project.root)):
        text = _mentions(path, texts, old.stem if path != user else "")  # its own code: always
        if text is None:
            continue
        edits = _Names(project, path, old, new).find(text)
        if path == user:
            class_name = user_class_name(old.stem)
            written = form_methods(text, class_name)
            methods = {
                method: default_handler_name(new_name, event)
                for event, method in doc.form.events.items()
                if method == default_handler_name(old.stem, event)
                and written is not None
                and method in written.names
            }
            edits += plan_rename(text, class_name, methods)
            edits.sort(key=lambda e: (e.line, e.column))
        if edits:
            files.append(FileEdits(path, text, edits))
    runs = any(c.file == _key(project.root, user) for c in load_run_configs(project.root))
    views = [
        path
        for path in sorted(old.parent.glob("*.pydeiform"))
        if path != old and ops.rename_shown_form(load_form(path)[0], old.stem, new_name)
    ]
    return FormRename(old, new, methods, files, runs or project.main_form == old, views)


def rename_form(project: Project, plan: FormRename) -> Project:
    """Do it. If a file cannot be written, all of them go back to what they were."""
    root, old, new = project.root, plan.old, plan.new
    config = root / "pyproject.toml"
    trio = form_files(old)
    before = {
        p: p.read_bytes() for p in {config, *trio, *plan.views, *(f.path for f in plan.files)}
    }
    texts = {f.path: apply_edits(read_code(f.path), f.edits) for f in plan.files}
    moved = {user_path(old): user_path(new)}
    try:
        for path in {*texts, *(p for p in trio if p == user_path(old))}:
            data = before[path]
            if path in texts:
                bom = b"\xef\xbb\xbf" if data.startswith(b"\xef\xbb\xbf") else b""
                data = bom + texts[path].encode("utf-8")
            moved.get(path, path).write_bytes(data)
        doc, _ = load_form(old)
        doc.form.name = new.stem
        for method, name in plan.methods.items():
            ops.rename_method(doc, method, name)
        save_form(doc, new)
        write_ui_module(new, doc)
        for path in plan.views:
            doc, _ = load_form(path)
            ops.rename_shown_form(doc, old.stem, new.stem)
            save_form(doc, path)
        if project.main_form == old:
            set_main_form(root, _key(root, new))
            project = replace(project, main_form=new)
        script, renamed = _key(root, user_path(old)), _key(root, user_path(new))
        configs = load_run_configs(root)
        save_run_configs(
            root, [replace(c, file=renamed) if c.file == script else c for c in configs]
        )
        for path in trio:
            path.unlink()
    except Exception as exc:
        _restore(before, [new, user_path(new), ui_path(new)], exc)
        raise
    return project


def _restore(before: dict[Path, bytes], created: list[Path], reason: Exception) -> None:
    failed = []
    for path, data in before.items():
        try:
            if not path.exists() or path.read_bytes() != data:
                path.write_bytes(data)
        except OSError:
            failed.append(path.name)
    if failed:  # keep the new files: they can have the only copy
        raise ProjectError(f"{reason}. Could not restore: {', '.join(failed)}") from reason
    for path in created:
        path.unlink(missing_ok=True)
