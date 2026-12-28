"""Main window: menu, toolbar, activity bar, explorer, central area and console."""

import asyncio
import contextlib
import time
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

import flet as ft

from pydei.designer import (
    Match,
    Project,
    ProjectError,
    libraries_in,
    load_project,
    set_project_python,
    user_path,
    venv_python,
)

from . import projects, window_place
from .assets import LOGO_ICO, icon_path
from .bottom_panel import CONSOLE
from .breakpoints import Breakpoints
from .console_text import stderr_kind
from .database import DatabaseMenu
from .debug_controls import DebugControls
from .dialogs import ask, ask_text, show_error, show_message
from .editor_area import EditorArea
from .environment import (
    SyncError,
    UvNotFoundError,
    edit_libraries,
    installed_pythons,
    recreate,
    run_sync,
    venv_version,
)
from .explorer import Explorer
from .lsp import LanguageServer
from .preferences import Preferences
from .problems import Problem, reveal_length
from .project_settings import open_settings
from .run_dialog import RunDialog
from .run_targets import RunTargets, Target
from .runner import AppRunner
from .search_panel import SearchPanel
from .start_screen import StartScreen
from .state import StudioState
from .strings import TEXT
from .theme import apply_theme, mode_from_saved
from .title_bar import menu, recent_menu, theme_menu, title_bar
from .tracebacks import last_link
from .window import Studio


async def _open_from_terminal(page: ft.Page, studio: Studio, path: Path) -> Project | None:
    """The project in the folder of the command line, created there if the person agrees."""
    try:
        project = load_project(path)
    except ProjectError as exc:
        await show_error(page, TEXT["error"], str(exc))
        return None
    if project is not None:
        return project if await projects.ask_trust(page, studio, project) else None
    message = TEXT["create_project_prompt"].format(path=path)
    if not await ask(page, TEXT["create_project_title"], message):
        return None
    return await projects.create(page, studio, path, git=False)


def _environment_stamp(root: Path) -> tuple:
    """Changes when a sync may have changed the project's packages (or recreated the venv)."""
    files = (root / "pyproject.toml", root / "uv.lock", root / ".venv" / "pyvenv.cfg")
    return tuple(f.stat().st_mtime_ns if f.exists() else None for f in files)


def must_stop_before_sync(started: tuple | None, now: tuple) -> bool:
    """True when pyproject.toml or uv.lock changed since the language server started with
    `started` (None: never): the sync may replace packages that Jedi keeps open."""
    return started is not None and started[:2] != now[:2]


def restart_stamp(now: tuple, synced: bool) -> tuple:
    """The stamp to restart the language server with after a sync: after a failed one, a stamp
    that never matches, so the next sync stops the server again."""
    return now if synced else ("unsynced",)


def _restore_panel(studio: Studio) -> None:
    """Give the bottom panel the height it had last time, and save the next ones."""

    async def save(height: float) -> None:
        studio.prefs.set("panel_height", str(height))

    studio.bottom.on_resized = save
    try:
        studio.bottom.set_height(float(studio.prefs.get("panel_height") or ""))
    except ValueError:  # nothing (readable) saved: the default height
        pass


def _picker(text: ft.Text, tooltip: str) -> ft.PopupMenuButton:
    """A compact drop-down of the toolbar; the caller fills its items."""
    return ft.PopupMenuButton(
        content=ft.Container(
            ft.Row([text, ft.Icon(ft.Icons.EXPAND_MORE, size=16)], spacing=2, tight=True),
            height=28,
            padding=ft.Padding.only(left=10, right=6),
            border_radius=4,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
        ),
        padding=0,
        tooltip=tooltip,
        menu_position=ft.PopupMenuPosition.UNDER,
    )


def _tool_button(icon: ft.Icons, tooltip: str) -> ft.IconButton:
    return ft.IconButton(
        icon, icon_size=18, width=28, height=28, padding=0, tooltip=tooltip, disabled=True
    )


class _ActivityButton:
    """An activity-bar icon; the active one is bright, with a gold bar on its left edge."""

    def __init__(self, name: str, tooltip: str, on_click) -> None:
        self.image = ft.Image(src=str(icon_path(name)), width=24, height=24)
        self.control = ft.Container(
            content=self.image,
            width=48,
            height=44,
            alignment=ft.Alignment.CENTER,
            tooltip=tooltip,
            on_click=on_click,
        )
        self.set_active(False)

    def set_active(self, active: bool) -> None:
        self.image.color = ft.Colors.ON_SURFACE if active else ft.Colors.ON_SURFACE_VARIANT
        edge = ft.Colors.SECONDARY if active else ft.Colors.TRANSPARENT
        self.control.border = ft.Border.only(left=ft.BorderSide(2, edge))


async def main(page: ft.Page, studio: Studio) -> None:
    page.title = TEXT["app_title"]
    studio.prefs = Preferences()
    window_place.restore(page.window, studio.prefs, "main")
    page.window.icon = str(LOGO_ICO)
    page.bgcolor = ft.Colors.SURFACE
    page.padding = 0
    studio.main_page = page
    apply_theme(page, studio.theme_mode)

    # Installed before any await: closing the window during the startup dialogs must close the
    # whole Studio (and release the designer window, which waits for `ready`).
    async def request_close(e: ft.Event | None = None) -> None:
        if await studio.can_close(page):
            await studio.close()

    studio.request_close = request_close

    async def on_window_event(e: ft.WindowEvent) -> None:
        if e.type == ft.WindowEventType.CLOSE:
            await request_close()
        elif e.type == ft.WindowEventType.FOCUS:
            await studio.check_disk()  # files changed by other programs
        else:
            window_place.remember(page.window, studio.prefs, "main", e.type)

    page.window.prevent_close = True
    page.window.on_event = on_window_event
    page.update()
    studio.theme_mode = mode_from_saved(
        studio.prefs.get("theme")
    )  # before `ready`: the designer reads it
    apply_theme(page, studio.theme_mode)
    page.update()

    try:
        if studio.project_path is None:
            project = await StartScreen(page, studio).choose()
        else:
            project = await _open_from_terminal(page, studio, studio.project_path)
        # False: nothing of the project runs (Run, Debug, uv and the language server)
        env_usable = studio.trusted and await projects.prepare(page, project)
    except BaseException:
        await studio.close()
        raise
    if project is None:
        await studio.close()
        return
    projects.remember(studio.prefs, project.root)
    state = studio.state = StudioState(project)
    bottom = studio.bottom

    stderr = "err"  # the kind of its last line

    def on_output(stream: str, line: str) -> None:
        nonlocal stderr
        if stream == "stderr":
            stderr = stderr_kind(line, stderr)
        bottom.write(stderr if stream == "stderr" else "out", line)

    def on_exit(code: int | None) -> None:
        if code is None:
            bottom.write("info", TEXT["process_stopped"])
        else:
            bottom.write("err" if code else "ok", TEXT["process_exited"].format(code=code))
        bottom.write("exit")

    # The exit marker is flushed after the run's last lines; the controls read the runner's state
    # then, because a new run may have started since.
    runner = studio.runner = AppRunner(project.root, venv_python(project.root), on_output, on_exit)

    def on_notification(method: str, params: dict) -> None:  # on a client thread
        if studio.editor is None or studio.closing:
            return
        if method == "textDocument/publishDiagnostics":
            page.run_task(studio.editor.show_diagnostics, params["uri"], params["diagnostics"])

    def on_reset() -> None:  # on a client thread
        if studio.editor is not None and not studio.closing:
            page.run_task(studio.editor.clear_diagnostics)

    studio.lsp = LanguageServer(
        project.root,
        venv_python(project.root),
        on_notification=on_notification,
        on_status=lambda m: bottom.write("info", m),
        on_reset=on_reset,
    )
    studio.ready.set()

    async def new_form(type_name: str) -> None:
        """`type_name`: "Form" or "Dialog"."""
        if not await studio.can_discard(page):
            return
        state.typing = True
        try:
            kind = f"new_{type_name.lower()}"
            name = await ask_text(page, TEXT[kind], TEXT[f"{kind}_prompt"])
        finally:
            state.typing = False
        if name:
            try:
                state.new_form(name, type_name)
            except ProjectError as exc:
                show_message(page, str(exc))
                return
            studio.files_changed()
            await studio.show_designer()

    async def on_new_form(e: ft.Event) -> None:
        await new_form("Form")

    async def on_new_dialog(e: ft.Event) -> None:
        await new_form("Dialog")

    env_status = ft.Row(
        [ft.ProgressRing(width=16, height=16), ft.Text(TEXT["preparing_env"])], visible=False
    )
    run_button = ft.FilledButton(
        TEXT["run"],
        icon=ft.Icons.PLAY_ARROW,
        disabled=True,
        style=ft.ButtonStyle(
            bgcolor={
                ft.ControlState.DISABLED: ft.Colors.with_opacity(0.12, ft.Colors.ON_SURFACE),
                ft.ControlState.DEFAULT: ft.Colors.SECONDARY,
            },
            color={
                ft.ControlState.DISABLED: ft.Colors.ON_SURFACE_VARIANT,
                ft.ControlState.DEFAULT: ft.Colors.ON_SECONDARY,
            },
            icon_color={
                ft.ControlState.DISABLED: ft.Colors.ON_SURFACE_VARIANT,
                ft.ControlState.DEFAULT: ft.Colors.ON_SECONDARY,
            },
            shape=ft.RoundedRectangleBorder(radius=4),
            padding=ft.Padding.only(left=8, right=12),
            text_style=ft.TextStyle(size=13, weight=ft.FontWeight.W_600),
            icon_size=16,
            shadow_color=ft.Colors.TRANSPARENT,  # it shows through the disabled button
        ),
        height=28,
    )
    debug_button = ft.OutlinedButton(
        TEXT["debug"],
        icon=ft.Icons.BUG_REPORT_OUTLINED,
        disabled=True,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=4),
            padding=ft.Padding.only(left=8, right=12),
            text_style=ft.TextStyle(size=13, weight=ft.FontWeight.W_600),
            icon_size=16,
        ),
        height=28,
    )
    stop_button = _tool_button(ft.Icons.STOP, TEXT["stop_tip"])
    restart_button = _tool_button(ft.Icons.RESTART_ALT, TEXT["restart_tip"])
    targets = RunTargets(project.root, studio.prefs)  # what Run runs
    script_name = ft.Text(size=13)
    script_picker = _picker(script_name, TEXT["script_tip"])
    python_name = ft.Text(size=13)
    python_picker = _picker(python_name, TEXT["python_tip"])
    pythons: list[str] = []
    status_text = ft.TextStyle(color=ft.Colors.ON_TERTIARY, size=12)
    running_text = ft.Text(TEXT["running"], style=status_text)
    running_status = ft.Row(
        [ft.Icon(ft.Icons.CIRCLE, color=ft.Colors.SECONDARY, size=10), running_text],
        spacing=4,
        visible=False,
    )

    preparing = False
    database: DatabaseMenu | None = None  # until the Explorer is ready

    def refresh_run_controls() -> None:
        # Run stays enabled after a failed sync: clicking it syncs again (and shows the error).
        running = runner.is_running()
        env_status.visible = preparing
        run_button.disabled = debug_button.disabled = preparing or running or not env_usable
        stop_button.disabled = restart_button.disabled = not running
        running_status.visible = running
        running_text.value = debug.status()
        debug.refresh()
        python_picker.disabled = preparing or not env_usable
        restricted_bar.visible = not studio.trusted
        stop_trusting.disabled = preparing or not studio.trusted
        tests_item.disabled = run_button.disabled
        if database is not None:
            database.refresh(enabled=not run_button.disabled)
        show_python()
        page.update()

    editor = studio.editor = EditorArea(page)
    debug = DebugControls(studio, page, editor, runner, refresh_run_controls)
    studio.refresh_run_controls = refresh_run_controls
    state.on_saved = debug.edited  # the running app has the old form

    def keep_sync_process(process) -> None:
        studio.sync_process = process

    def choose_target(target: Target) -> None:
        targets.choose(target)
        show_scripts()
        page.update()

    def show_scripts() -> None:
        """Redraw the list of configurations and files to run."""
        with contextlib.suppress(ProjectError, OSError):  # half-typed: Run shows the error
            targets.reload()
        current = targets.current(explorer.scripts)

        def name_of(target: Target) -> str:
            if isinstance(target, Path):
                return target.relative_to(project.root).as_posix()
            return target.name

        def item(target: Target) -> ft.PopupMenuItem:
            return ft.PopupMenuItem(
                content=name_of(target),
                height=32,
                checked=target == current,
                on_click=lambda e: choose_target(target),
            )

        name = name_of(current)
        script_name.value = current.name
        run_button.tooltip = TEXT["run_tip"].format(script=name)
        debug_button.tooltip = TEXT["debug_tip"].format(script=name)
        # `checked` lines its text up with the others
        edit = ft.PopupMenuItem(
            content=TEXT["edit_configs"], height=32, checked=False, on_click=edit_configs
        )
        groups = [[item(t) for t in targets.configs], [item(p) for p in explorer.scripts], [edit]]
        # an empty item is a line between two groups
        items = [i for group in groups if group for i in (ft.PopupMenuItem(), *group)]
        script_picker.items = items[1:]

    async def edit_configs(e: ft.Event | None = None) -> None:
        file = project.root / "pyproject.toml"
        tab = editor.tabs.find(file)
        if tab is not None and not await editor.save(tab):
            return
        try:
            targets.reload()
        except (ProjectError, OSError) as exc:
            await show_error(page, TEXT["error"], str(exc))
            return

        async def save(*changes) -> None:
            targets.save(*changes)
            show_scripts()
            page.update()
            await editor.check_disk()  # pyproject.toml may be open

        files = [path.relative_to(project.root).as_posix() for path in explorer.scripts]
        current = targets.current(explorer.scripts)
        selected = None if isinstance(current, Path) else current.name
        RunDialog(page, targets.configs, targets.values, files, selected, save).show()

    def show_python() -> None:
        version = venv_version(project.root)
        python_name.value = f"Python {version}" if version else TEXT["python_none"]
        python_picker.items = [
            ft.PopupMenuItem(
                content=f"Python {found}",
                height=32,
                checked=found == version,
                on_click=lambda e, found=found: choose_python(found),
            )
            for found in pythons
        ] or [ft.PopupMenuItem(content=TEXT["no_pythons"], height=32, disabled=True)]

    async def choose_python(version: str) -> None:
        nonlocal project
        if preparing or version == venv_version(project.root):
            return
        message = TEXT["change_python"].format(version=version)
        if not await ask(page, TEXT["change_python_title"], message):
            return
        await asyncio.to_thread(runner.stop)
        try:
            set_project_python(project.root, version)
        except (ProjectError, OSError) as exc:
            await show_error(page, TEXT["error"], str(exc))
            return
        project = state.project = replace(state.project, python=version)
        await editor.check_disk()  # pyproject.toml may be open in a tab
        await prepare_env(recreate)

    async def find_pythons() -> None:
        pythons[:] = await asyncio.to_thread(installed_pythons)
        show_python()
        page.update()

    async def prepare_env(sync=run_sync, can_recreate: bool = True) -> bool:
        """Sync the project's .venv; True when it is ready to run the app."""
        nonlocal preparing
        if not env_usable or preparing:
            return False
        preparing = True
        refresh_run_controls()
        ready = False
        if not (project.root / ".venv").exists():
            bottom.expand()  # the first install can take minutes: show it
        stopped = False  # the language server, so the sync can replace what Jedi holds open
        while True:
            bottom.write("info", TEXT["preparing_env"])
            lsp = studio.lsp
            # also when it is down: after a crash it comes back by itself, maybe during the sync
            if sync is recreate or must_stop_before_sync(
                lsp.environment, _environment_stamp(project.root)
            ):
                await asyncio.to_thread(lsp.stop)
                stopped = True
            try:
                await asyncio.to_thread(
                    sync,
                    project,
                    on_start=keep_sync_process,
                    on_line=lambda line: bottom.write("info", line),
                )
                ready = True
            except UvNotFoundError:
                await show_error(page, TEXT["env_error_title"], TEXT["uv_not_found"])
            except SyncError as exc:
                if studio.closing:
                    break
                for line in exc.output.splitlines():
                    bottom.write("err", line)
                bottom.expand()
                if not can_recreate:
                    break
                title = TEXT["env_error_title"]
                no = TEXT["close"]
                if await ask(page, title, TEXT["sync_failed"], yes=TEXT["recreate"], no=no):
                    sync = recreate
                    continue
            break
        studio.sync_process = None
        if (ready or stopped) and not studio.closing:
            # restarted when the sync may have changed packages, so Jedi sees them; and after a
            # failed sync too, when it was stopped for it
            stamp = restart_stamp(_environment_stamp(project.root), synced=ready)
            await asyncio.to_thread(studio.lsp.ensure, stamp)
        preparing = False
        refresh_run_controls()
        return ready

    async def install(add: set[str], remove: set[str]) -> None:
        """Change the libraries of the project; if that fails, it goes back to what it was."""
        await asyncio.to_thread(runner.stop)
        try:
            undo = await asyncio.to_thread(edit_libraries, project.root, add, remove)
        except UvNotFoundError:
            await show_error(page, TEXT["env_error_title"], TEXT["uv_not_found"])
            return
        except SyncError as exc:
            for line in exc.output.splitlines():
                bottom.write("err", line)
            bottom.expand()
        else:
            await editor.check_disk()  # pyproject.toml may be open
            if await prepare_env(can_recreate=False):
                show_message(page, TEXT["libraries_ready"])
                return
            if studio.closing:
                return
            undo()
            await editor.check_disk()
            await prepare_env(can_recreate=False)
        await show_error(page, TEXT["env_error_title"], TEXT["libraries_failed"])

    async def project_settings(e: ft.Event | None = None) -> None:
        locked = None
        if not env_usable:
            locked = TEXT["runtime_not_found" if studio.trusted else "libraries_restricted"]
        elif preparing:
            locked = TEXT["libraries_busy"]
        await open_settings(page, studio, locked, install)

    async def trust(e: ft.Event) -> None:
        nonlocal env_usable
        if studio.trusted:  # a second click
            return
        projects.set_trust(studio, project.root, True)
        refresh_run_controls()
        page.run_task(find_pythons)
        env_usable = await projects.prepare(page, project)
        await editor.check_disk()  # pyproject.toml may be open, and have a new runtime path
        await prepare_env()

    async def distrust(e: ft.Event) -> None:
        nonlocal env_usable
        if preparing or not studio.trusted:
            return
        projects.set_trust(studio, project.root, False)
        env_usable = False
        refresh_run_controls()
        await asyncio.to_thread(runner.stop)
        await asyncio.to_thread(studio.lsp.stop)
        refresh_run_controls()

    restricted_bar = ft.Container(
        ft.Row(
            [
                ft.Text(
                    spans=[
                        ft.TextSpan(TEXT["restricted"], ft.TextStyle(weight=ft.FontWeight.W_600)),
                        ft.TextSpan(" " + TEXT["restricted_text"]),
                    ],
                    color=ft.Colors.ON_SECONDARY,
                    expand=True,
                ),
                ft.OutlinedButton(
                    TEXT["trust_project"],
                    on_click=trust,
                    style=ft.ButtonStyle(
                        color=ft.Colors.ON_SECONDARY,
                        side=ft.BorderSide(1, ft.Colors.ON_SECONDARY),
                        shape=ft.RoundedRectangleBorder(radius=4),
                    ),
                ),
            ]
        ),
        data="restricted",
        bgcolor=ft.Colors.SECONDARY,
        padding=ft.Padding.symmetric(horizontal=12, vertical=6),
    )
    tests_item = ft.MenuItemButton(
        content=ft.Text(TEXT["run_tests"]), on_click=lambda e: on_tests(e)
    )
    stop_trusting = ft.MenuItemButton(content=ft.Text(TEXT["stop_trusting"]), on_click=distrust)

    async def run(debugging: bool = False, module: Sequence[str] = ()) -> None:
        """Run the app, or a `module` of the project's environment."""
        studio.save()
        if not await studio.editor.save_all():  # a cancelled save: don't run old code
            return
        # a running app locks files in .venv that uv may need to replace
        await asyncio.to_thread(runner.stop)  # up to a few seconds
        if studio.closing:
            return
        bottom.show_tab(CONSOLE)
        bottom.write("info", TEXT["run_separator"].format(time=time.strftime("%H:%M:%S")))
        if await prepare_env():
            if module:
                runner.start(module=module)
                refresh_run_controls()
                return
            try:
                targets.reload()
                scripts = [path for path in explorer.scripts if path.exists()]
                missing = targets.apply(runner, targets.current(scripts))
            except (ProjectError, OSError) as exc:
                bottom.write("err", str(exc))
                return
            if missing:
                names = ", ".join(missing)
                bottom.write("info", TEXT["no_local_value"].format(names=names))
            if debugging:
                await debug.start()
            else:
                runner.start()
            refresh_run_controls()

    async def on_run(e: ft.Event) -> None:
        await run(debugging=False)

    async def on_debug(e: ft.Event) -> None:
        await run(debugging=True)

    async def on_tests(e: ft.Event) -> None:
        if "tests" not in libraries_in(project.root):
            show_message(page, TEXT["no_pytest"])
            return
        await run(module=["pytest", "--tb=short", "--color=yes"])

    async def on_restart(e: ft.Event) -> None:
        await run(debugging=runner.debug_port is not None)

    async def on_stop(e: ft.Event) -> None:
        await asyncio.to_thread(runner.stop)
        refresh_run_controls()

    run_button.on_click = on_run
    debug_button.on_click = on_debug
    restart_button.on_click = on_restart
    stop_button.on_click = on_stop

    async def on_show_designer(e: ft.Event) -> None:
        await studio.show_designer()

    async def find_in_files(e: ft.Event | None = None) -> None:
        await show_panel(search, keep=True)
        await search.focus()

    async def replace_in_files(e: ft.Event | None = None) -> None:
        search.show_replace(True)
        await find_in_files()
        search.refresh()

    editor.on_find_in_files = find_in_files
    editor.lsp = studio.lsp
    editor.root = project.root
    editor.breakpoints = Breakpoints(project.root)
    editor.breakpoints.restore(studio.prefs)
    editor.on_edited = debug.edited
    editor.on_evaluate = debug.panel.evaluate
    bottom.debug_view.content = debug.panel.control

    def on_breakpoints() -> None:
        editor.breakpoints.save(studio.prefs)
        debug.sync_breakpoints()

    editor.on_breakpoints = on_breakpoints

    async def open_problem(problem: Problem) -> None:
        await editor.open(problem.path, preview=False)
        if editor.tabs.find(problem.path) is not None:  # opened (open shows why it didn't)
            uri = problem.path.as_uri()
            line, column = problem.line + 1, problem.column + 1
            await editor.editor.reveal(uri, line, column, reveal_length(problem))

    async def open_link(path: Path, line: int) -> None:
        await editor.go_to(project.root / path, line)  # an app may print a relative path

    async def go_to_last_error() -> None:
        link = last_link(
            bottom.lines_from_last(), lambda path: editor.users_code(project.root / path)
        )
        if link is None:
            show_message(page, TEXT["no_error"])
        else:
            await open_link(*link)

    bottom.on_link = open_link

    async def copy_console(text: str) -> None:
        await ft.Clipboard().set(text)
        show_message(page, TEXT["copied"])

    bottom.on_copy = copy_console

    editor.on_problems = lambda: bottom.show_problems(
        editor.problems.all(), project.root, open_problem
    )
    editor.on_problems()  # "No problems" until the server says otherwise
    center = editor.control

    async def open_match(match: Match) -> None:
        await editor.open(match.path)
        if editor.tabs.find(match.path) is not None:  # opened (open shows why it didn't)
            uri = match.path.as_uri()
            await editor.editor.reveal(uri, match.line, match.column, match.length)

    search = SearchPanel(project.root, open_match, page, editor)

    async def run_action(action_id: str) -> None:
        if editor.tabs.active is not None:
            await editor.editor.run_action(action_id)

    async def open_file(path: Path, edit: bool = False) -> None:
        """`edit`: keep its tab and take the keyboard to the text."""
        if path.suffix == ".pydeiform":
            await studio.open_form(page, path)
            return
        await editor.open(path, preview=not edit)
        if edit and editor.tabs.find(path) is not None:
            await editor.editor.focus()

    def shortcut(button: ft.Control):
        """What a key does: the same as its button, when the button is enabled."""

        async def press() -> None:
            if not button.disabled:
                await button.on_click(None)

        return press

    async def debug_or_continue() -> None:
        await shortcut(debug_button if debug.continue_button.disabled else debug.continue_button)()

    step_over, step_into, step_out = debug.step_buttons
    editor.commands = {
        "f5": debug_or_continue,
        "ctrl+f5": shortcut(run_button),
        "f4": go_to_last_error,
        "f6": shortcut(debug.pause_button),
        "f10": shortcut(step_over),
        "f11": shortcut(step_into),
        "shift+f11": shortcut(step_out),
        "shift+f5": shortcut(stop_button),
        "ctrl+shift+f5": shortcut(restart_button),
        "ctrl+shift+h": replace_in_files,
    }

    def on_refreshed() -> None:
        show_scripts()
        script_picker.update()
        refresh_search()

    def refresh_search() -> None:
        if side_panel.visible and side_panel.content is search.control:
            search.refresh()

    explorer = Explorer(studio, page, open_file, editor.renamed, editor.deleted)
    show_scripts()
    explorer.on_refreshed = on_refreshed

    async def begin_database() -> bool:
        nonlocal preparing
        studio.save()
        if not await editor.save_all() or runner.is_running() or not await prepare_env():
            return False
        preparing = True  # nothing else uses the environment meanwhile
        refresh_run_controls()
        return True

    def end_database() -> None:
        nonlocal preparing
        preparing = False
        studio.sync_process = None
        explorer.refresh()
        refresh_run_controls()

    async def open_new(path: Path, edit: bool) -> None:
        explorer.refresh()
        await open_file(path, edit)

    database = DatabaseMenu(page, studio, begin_database, end_database, open_new, editor.deleted)
    session_key = f"tabs:{project.root}"
    session = studio.prefs.get(session_key)
    restoring = True  # don't keep half of the tabs

    def on_tabs() -> None:
        nonlocal session
        explorer.sync()
        if not restoring and (now := editor.session()) != session:
            session = now
            studio.prefs.set(session_key, now)

    async def check_disk() -> None:
        explorer.check_disk()
        await editor.check_disk()

    studio.check_disk = check_disk
    editor.on_tabs = on_tabs
    editor.on_text = refresh_search
    studio.files_changed = explorer.refresh

    def form_renamed(old: Path, new: Path) -> None:
        targets.moved(user_path(old), user_path(new))
        explorer.form_renamed(old, new)

    studio.form_renamed = form_renamed
    side_panel = ft.Container(
        content=explorer.control, width=260, padding=4, bgcolor=ft.Colors.SURFACE_CONTAINER_LOW
    )

    async def show_panel(panel, keep: bool = False) -> None:
        """Show the Explorer or the search panel; the visible one's icon hides the side bar."""
        if side_panel.visible and side_panel.content is panel.control and not keep:
            side_panel.visible = False
        else:
            side_panel.content = panel.control
            side_panel.visible = True
        explorer_button.set_active(side_panel.visible and side_panel.content is explorer.control)
        search_button.set_active(side_panel.visible and side_panel.content is search.control)
        page.update()

    async def toggle_explorer(e: ft.Event | None = None) -> None:
        await show_panel(explorer)

    async def toggle_search(e: ft.Event | None = None) -> None:
        await show_panel(search)
        refresh_search()

    async def save_all(e: ft.Event | None = None) -> None:
        studio.save()
        await editor.save_all()

    async def new_project(e: ft.Event) -> None:
        projects.open_in_new_studio("--new")

    async def existing_project(e: ft.Event) -> None:
        folder = await projects.pick_folder(TEXT["choose_project"])
        if folder is not None:
            await recent_project(folder)

    async def recent_project(root: Path) -> None:
        if await projects.find(page, root) is not None:
            projects.open_in_new_studio(str(root))

    def command(key: str):
        async def run_command(e: ft.Event) -> None:
            await editor.commands[key]()

        return run_command

    def recent_projects() -> ft.SubmenuButton:
        others = [root for root in projects.recent(studio.prefs) if root != project.root]
        return recent_menu(others, recent_project)

    recent = recent_projects()

    def refresh_recent(e: ft.Event) -> None:
        """Another Studio may have opened a project since."""
        now = recent_projects()
        recent.controls, recent.disabled = now.controls, now.disabled
        recent.update()

    file_items: list = [
        (TEXT["new_project"], new_project),
        (TEXT["existing_project"], existing_project),
        recent,
        stop_trusting,
        (TEXT["new_form"], on_new_form),
        (TEXT["new_dialog"], on_new_dialog),
        (TEXT["new_file"], lambda e: explorer.new_item(folder=False)),
        (TEXT["new_folder"], lambda e: explorer.new_item(folder=True)),
        (TEXT["save"], lambda e: editor.save()),
        (TEXT["save_all"], save_all),
        (TEXT["exit"], request_close),
    ]
    file_menu = menu(TEXT["menu_file"], file_items)
    file_menu.on_open = refresh_recent
    menus = [
        file_menu,
        menu(
            TEXT["menu_edit"],
            [
                (TEXT["find"], lambda e: run_action("actions.find")),
                (TEXT["replace"], lambda e: run_action("editor.action.startFindReplaceAction")),
                (TEXT["find_in_files"], find_in_files),
                (TEXT["replace_in_files"], replace_in_files),
            ],
        ),
        menu(TEXT["menu_project"], [(TEXT["project_settings_item"], project_settings)]),
        database.control,
        menu(
            TEXT["menu_run"],
            [
                (TEXT["debug_item"], command("f5")),
                (TEXT["run_item"], command("ctrl+f5")),
                (TEXT["stop_tip"], command("shift+f5")),
                (TEXT["restart_tip"], command("ctrl+shift+f5")),
                (TEXT["pause_tip"], command("f6")),
                (TEXT["step_over_item"], command("f10")),
                (TEXT["step_into_item"], command("f11")),
                (TEXT["step_out_item"], command("shift+f11")),
                (TEXT["last_error"], command("f4")),
                tests_item,
                (TEXT["edit_configs"], edit_configs),
                (TEXT["toggle_breakpoint"], lambda e: editor.toggle_breakpoint()),
                (TEXT["clear_breakpoints"], lambda e: editor.clear_breakpoints()),
            ],
        ),
        menu(
            TEXT["menu_view"],
            [
                (TEXT["explorer"], toggle_explorer),
                (TEXT["designer"], on_show_designer),
                (TEXT["console"], lambda e: bottom.expand()),
                theme_menu(studio),
            ],
        ),
    ]
    toolbar = ft.Container(
        ft.Row(
            [
                run_button,
                debug_button,
                stop_button,
                restart_button,
                debug.buttons,
                ft.Container(width=4),
                script_picker,
                ft.Container(expand=True),
                env_status,
                python_picker,
            ],
            spacing=4,
        ),
        padding=ft.Padding.symmetric(horizontal=8, vertical=4),
        border=ft.Border.only(bottom=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT)),
    )
    explorer_button = _ActivityButton("explorer", TEXT["explorer"], toggle_explorer)
    search_button = _ActivityButton("search", TEXT["search"], toggle_search)
    designer_button = _ActivityButton("designer", TEXT["designer"], on_show_designer)
    explorer_button.set_active(True)
    activity_bar = ft.Container(
        width=48,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        content=ft.Column(
            [explorer_button.control, search_button.control, designer_button.control], spacing=0
        ),
    )
    status_bar = ft.Container(
        ft.Row(
            [ft.Text(project.name, style=status_text), running_status],
            spacing=16,
        ),
        height=22,
        bgcolor=ft.Colors.TERTIARY,
        padding=ft.Padding.symmetric(horizontal=10),
    )

    page.add(
        ft.Column(
            [
                title_bar(page, studio, menus),
                restricted_bar,
                toolbar,
                ft.Row(
                    [activity_bar, side_panel, ft.VerticalDivider(width=1), center],
                    expand=True,
                    vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                    spacing=0,
                ),
                bottom.control,
                status_bar,
            ],
            expand=True,
            spacing=0,
        )
    )
    page.title = f"{TEXT['app_title']} — {project.name}"

    async def on_keyboard(e: ft.KeyboardEvent) -> None:
        # With the focus in Monaco these keys reach the editor's shortcuts instead.
        if e.ctrl and e.shift and e.key.upper() == "F":
            await find_in_files()
        elif e.ctrl and e.shift and e.key.upper() == "H":
            await replace_in_files()
        elif e.ctrl and e.key.upper() == "S":
            await editor.save()
        elif e.ctrl and e.key.upper() == "W" and editor.tabs.active is not None:
            await editor.close(editor.tabs.active)
        elif e.key in ("F4", "F5", "F6", "F10", "F11") and not e.alt:
            name = "+".join([*["ctrl"] * e.ctrl, *["shift"] * e.shift, e.key.lower()])
            if name in editor.commands:
                await editor.commands[name]()
        elif e.key == "F9" and not (e.ctrl or e.shift or e.alt):
            await editor.toggle_breakpoint()
        elif e.alt and e.key == "Arrow Left":
            await editor.go_back()
        elif not (e.ctrl or e.shift or e.alt):
            await explorer.press(e.key)

    page.on_keyboard_event = on_keyboard

    refresh_run_controls()

    bottom.limit = lambda: (page.height or 800) * 0.7
    _restore_panel(studio)
    page.run_task(bottom.flush_loop)
    if studio.trusted:  # uv runs the Pythons it finds
        page.run_task(find_pythons)
    await studio.open_form(page, project.main_form)
    await editor.restore_session(session)
    restoring = False
    on_tabs()  # some of the files may be gone
    await prepare_env()
