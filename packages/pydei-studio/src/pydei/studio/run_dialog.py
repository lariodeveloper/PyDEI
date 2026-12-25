"""The window that creates, changes and deletes the run configurations."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

import flet as ft

from pydei.designer import ProjectError, RunConfig

from .run_targets import Values
from .strings import TEXT

Save = Callable[[list[RunConfig], Values, dict[str, str]], Awaitable[None]]


@dataclass
class _Variable:
    name: str = ""
    value: str = ""
    local: bool = True  # so a password doesn't end up in Git by accident


@dataclass
class _Draft:
    name: str
    file: str = "src/main.py"
    args: str = ""
    folder: str = ""
    variables: list[_Variable] = field(default_factory=list)
    original: str | None = None  # the name it was saved with

    @classmethod
    def of(cls, config: RunConfig, local: dict[str, str]) -> "_Draft":
        variables = [_Variable(k, v, False) for k, v in config.env.items()]
        variables += [_Variable(k, local.get(k, "")) for k in config.local_env]
        return cls(config.name, config.file, config.args, config.folder, variables, config.name)

    def config(self) -> RunConfig:
        used = [v for v in self.variables if v.name.strip() or v.value]
        shared = [v.name.strip() for v in used if not v.local]
        if len(set(shared)) < len(shared):  # a dict would keep only the last one
            twice = next(name for name in shared if shared.count(name) > 1)
            raise ProjectError(TEXT["variable_twice"].format(config=self.name, name=twice))
        return RunConfig(
            name=self.name.strip(),
            file=self.file,
            args=self.args.strip(),
            folder=self.folder.strip(),
            env={v.name.strip(): v.value for v in used if not v.local},
            local_env=tuple(v.name.strip() for v in used if v.local),
        )

    def local_values(self) -> dict[str, str]:
        return {v.name.strip(): v.value for v in self.variables if v.local and v.value}


class _Row(ft.Row):
    """A variable: its name, its value, whether it is local, and a button to remove it."""

    def __init__(self, variable: _Variable, on_remove: Callable[[_Variable], None]) -> None:
        self.name = ft.TextField(
            label=TEXT["variable"],
            value=variable.name,
            dense=True,
            expand=2,
            on_change=lambda e: setattr(variable, "name", self.name.value),
        )
        self.value = ft.TextField(
            label=TEXT["value"],
            value=variable.value,
            dense=True,
            expand=3,
            password=variable.local,
            can_reveal_password=variable.local,
            on_change=lambda e: setattr(variable, "value", self.value.value),
        )

        def on_local(e: ft.Event) -> None:
            variable.local = self.local.value
            self.value.password = self.value.can_reveal_password = variable.local

        self.local = ft.Checkbox(
            label=TEXT["local"],
            value=variable.local,
            tooltip=TEXT["local_tip"],
            on_change=on_local,
        )
        self.remove = lambda e: on_remove(variable)
        close = ft.IconButton(
            ft.Icons.CLOSE, icon_size=16, tooltip=TEXT["remove_variable"], on_click=self.remove
        )
        super().__init__([self.name, self.value, self.local, close], spacing=8)


class RunDialog:
    """Works on drafts: nothing changes in the project before Save."""

    def __init__(
        self,
        page: ft.Page,
        configs: list[RunConfig],
        values: Values,
        files: list[str],
        selected: str | None,
        save: Save,
    ) -> None:
        self.page = page
        self.files = files
        self._save = save
        self.drafts = [_Draft.of(c, values.get(c.name, {})) for c in configs]
        first = self.drafts[0] if self.drafts else None
        self.draft = next((d for d in self.drafts if d.name == selected), first)

        def text(label: str, name: str) -> ft.TextField:
            def on_change(e: ft.Event) -> None:
                setattr(self.draft, name, e.control.value)
                if name == "name":
                    self._draw_list()

            return ft.TextField(label=label, dense=True, on_change=on_change)

        self.name = text(TEXT["file_name"], "name")
        self.args = text(TEXT["arguments"], "args")
        self.folder = text(TEXT["folder"], "folder")
        self.file = ft.Dropdown(
            label=TEXT["file"],
            dense=True,
            expand=True,
            menu_height=300,
            on_select=lambda e: setattr(self.draft, "file", self.file.value),
        )
        self._variables = ft.Column(spacing=8)
        add = ft.TextButton(TEXT["add_variable"], icon=ft.Icons.ADD, on_click=self.add_variable)
        self.form = ft.Column(
            [
                self.name,
                ft.Row([self.file]),
                self.args,
                self.folder,
                ft.Text(TEXT["env_variables"], weight=ft.FontWeight.W_600),
                self._variables,
                ft.Row([add]),
            ],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            expand=True,
        )
        self._empty = ft.Text(TEXT["no_configs"])
        self._list = ft.ListView(expand=True, spacing=2)
        self._delete = ft.TextButton(TEXT["delete"], on_click=self.delete)
        self.error = ft.Text(color=ft.Colors.ERROR, visible=False, selectable=True)
        self._draw()

    @property
    def rows(self) -> list[_Row]:
        return self._variables.controls

    def show(self) -> None:
        buttons = ft.Row([ft.TextButton(TEXT["new"], on_click=self.new), self._delete], spacing=0)
        side = ft.Column([self._list, buttons], width=190)
        # the padding keeps the first field's label and the scroll bar clear of the edges
        form = ft.Container(
            ft.Column([self.form, self._empty]),
            padding=ft.Padding.only(top=8, right=12),
            expand=True,
        )
        body = ft.Row(
            [side, ft.VerticalDivider(width=1), form],
            spacing=16,
            expand=True,
            vertical_alignment=ft.CrossAxisAlignment.START,
        )
        self.page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text(TEXT["run_configs"]),
                content=ft.Container(ft.Column([body, self.error]), width=760, height=440),
                actions=[
                    ft.TextButton(TEXT["save"], on_click=self.on_save),
                    ft.TextButton(TEXT["cancel"], on_click=self.cancel),
                ],
            )
        )

    def _draw_list(self) -> None:
        self._list.controls = [
            ft.TextButton(
                ft.Text(draft.name, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                on_click=lambda e, draft=draft: self.select(draft),
                style=ft.ButtonStyle(
                    alignment=ft.Alignment.CENTER_LEFT,
                    shape=ft.RoundedRectangleBorder(radius=4),
                    bgcolor=ft.Colors.SECONDARY_CONTAINER if draft is self.draft else None,
                ),
            )
            for draft in self.drafts
        ]

    def _draw(self) -> None:
        self._draw_list()
        draft = self.draft
        self.form.visible = draft is not None
        self._empty.visible = self._delete.disabled = draft is None
        if draft is None:
            return
        self.name.value, self.args.value, self.folder.value = draft.name, draft.args, draft.folder
        files = self.files if draft.file in self.files else [draft.file, *self.files]
        self.file.options = [ft.DropdownOption(key=f, text=f) for f in files]
        self.file.value = draft.file
        self._variables.controls = [_Row(v, self._remove_variable) for v in draft.variables]

    def select(self, draft: _Draft | None) -> None:
        self.draft = draft
        self._draw()
        self.page.update()

    def new(self, e: ft.Event | None) -> None:
        names = {draft.name for draft in self.drafts}
        name, number = TEXT["new_config"], 2
        while name in names:
            name, number = f"{TEXT['new_config']} {number}", number + 1
        self.drafts.append(_Draft(name))
        self.select(self.drafts[-1])

    def delete(self, e: ft.Event | None) -> None:
        index = self.drafts.index(self.draft)
        del self.drafts[index]
        self.select(self.drafts[min(index, len(self.drafts) - 1)] if self.drafts else None)

    def add_variable(self, e: ft.Event | None) -> None:
        self.draft.variables.append(_Variable())
        self.select(self.draft)

    def _remove_variable(self, variable: _Variable) -> None:
        self.draft.variables = [v for v in self.draft.variables if v is not variable]
        self.select(self.draft)

    async def on_save(self, e: ft.Event | None) -> None:
        try:
            configs = [draft.config() for draft in self.drafts]
            local = {c.name: d.local_values() for c, d in zip(configs, self.drafts, strict=True)}
            renamed = {
                d.original: c.name
                for c, d in zip(configs, self.drafts, strict=True)
                if d.original is not None
            }
            values = {name: found for name, found in local.items() if found}
            await self._save(configs, values, renamed)
        except (ProjectError, OSError) as exc:
            self.error.value, self.error.visible = str(exc), True
            self.page.update()
            return
        self.page.pop_dialog()

    def cancel(self, e: ft.Event | None) -> None:
        self.page.pop_dialog()
