"""Main window of the Studio (spec 8.2): toolbar and panels."""

import asyncio
import subprocess
import time
from pathlib import Path

import flet as ft

from pydei.core import FormError
from pydei.designer import (
    OperationError,
    ProjectError,
    SourceResult,
    create_project,
    ensure_runtime_source,
    list_forms,
    load_project,
    project_name_from_folder,
    venv_python,
)

from .bottom_panel import BottomPanel
from .design_area import build_design_area, build_palette
from .dialogs import ask, ask_text, show_error, show_message
from .environment import SyncError, UvNotFoundError, find_runtime_dir, recreate, run_sync
from .inspector import build_inspector
from .runner import AppRunner, kill_tree
from .state import StudioState
from .strings import TEXT
from .tree import build_tree


def panel(title: str, content: ft.Control, **kwargs) -> ft.Container:
    return ft.Container(
        content=ft.Column(
            [ft.Text(title, weight=ft.FontWeight.BOLD), content], expand=True, spacing=4
        ),
        padding=8,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        **kwargs,
    )


async def studio_main(page: ft.Page, project_path: Path) -> None:
    page.title = TEXT["app_title"]
    page.window.maximized = True
    try:
        project = load_project(project_path)
    except ProjectError as exc:
        await show_error(page, TEXT["error"], str(exc))
        await page.window.close()
        return
    runtime_dir = find_runtime_dir()
    env_usable = runtime_dir is not None
    if project is None:
        message = TEXT["create_project_prompt"].format(path=project_path)
        if not await ask(page, TEXT["create_project_title"], message):
            await page.window.close()
            return
        if runtime_dir is None:
            await show_error(page, TEXT["env_error_title"], TEXT["runtime_not_found"])
            await page.window.close()
            return
        try:
            name = project_name_from_folder(project_path)
            project = create_project(project_path, name, runtime_dir)
        except ProjectError as exc:
            await show_error(page, TEXT["error"], str(exc))
            await page.window.close()
            return
    elif runtime_dir is None:
        await show_error(page, TEXT["env_error_title"], TEXT["runtime_not_found"])
    else:
        try:
            if ensure_runtime_source(project.root, runtime_dir) is SourceResult.FIXED:
                show_message(page, TEXT["source_fixed"])
        except (ProjectError, OSError) as exc:
            await show_error(page, TEXT["env_error_title"], str(exc))
            env_usable = False

    state = StudioState(project)

    def on_output(stream: str, line: str) -> None:
        bottom.write("err" if stream == "stderr" else "out", line)

    def on_exit(code: int | None) -> None:
        if code is None:
            bottom.write("info", TEXT["process_stopped"])
        else:
            bottom.write("info", TEXT["process_exited"].format(code=code))
        bottom.write("exit")

    runner = AppRunner(project.root, venv_python(project.root), on_output, on_exit)
    # The exit marker is flushed after the run's last lines; the controls read the runner's state
    # then, because a new run may have started since.
    bottom = BottomPanel(on_exit_flushed=lambda: refresh_run_controls())

    async def open_form(path: Path) -> None:
        try:
            warnings = state.open_form(path)
        except (FormError, OSError) as exc:
            await show_error(page, TEXT["cannot_open_form"].format(name=path.name), str(exc))
            return
        if warnings:
            text = "; ".join(f"{w.path}: {w.message}" for w in warnings)
            show_message(page, TEXT["form_warnings"].format(warnings=text))

    async def can_discard() -> bool:
        return not state.dirty or await ask(page, TEXT["app_title"], TEXT["unsaved_changes"])

    async def on_new_form(e: ft.Event) -> None:
        if not await can_discard():
            return
        state.typing = True
        try:
            name = await ask_text(page, TEXT["new_form"], TEXT["new_form_prompt"])
        finally:
            state.typing = False
        if name:
            try:
                state.new_form(name)
            except ProjectError as exc:
                show_message(page, str(exc))

    def open_item(path: Path) -> ft.PopupMenuItem:
        async def on_click(e: ft.Event) -> None:
            if path != state.form_path and await can_discard():
                await open_form(path)

        return ft.PopupMenuItem(content=str(path.relative_to(project.root)), on_click=on_click)

    open_menu = ft.PopupMenuButton(content=ft.Text(TEXT["open_form"]), items=[])

    def on_open_menu(e: ft.Event) -> None:
        open_menu.items = [open_item(p) for p in list_forms(project)]
        open_menu.update()

    open_menu.on_open = on_open_menu

    def save() -> None:
        if state.doc is not None:
            state.save()

    env_status = ft.Row(
        [ft.ProgressRing(width=16, height=16), ft.Text(TEXT["preparing_env"])], visible=False
    )
    run_button = ft.Button(TEXT["run"], icon=ft.Icons.PLAY_ARROW, disabled=True)
    stop_button = ft.Button(TEXT["stop"], icon=ft.Icons.STOP, disabled=True)
    restart_button = ft.Button(TEXT["restart"], icon=ft.Icons.RESTART_ALT, disabled=True)
    running_status = ft.Row(
        [ft.Icon(ft.Icons.CIRCLE, color=ft.Colors.GREEN, size=12), ft.Text(TEXT["running"])],
        visible=False,
    )

    preparing = False
    closing = False
    sync_process: subprocess.Popen | None = None

    def refresh_run_controls() -> None:
        # Run stays enabled after a failed sync: clicking it syncs again (and shows the error).
        running = runner.is_running()
        env_status.visible = preparing
        run_button.disabled = preparing or running or not env_usable
        stop_button.disabled = restart_button.disabled = not running
        running_status.visible = running
        page.update()

    def keep_sync_process(process: subprocess.Popen) -> None:
        nonlocal sync_process
        sync_process = process

    async def prepare_env() -> bool:
        """Sync the project's .venv; True when it is ready to run the app."""
        nonlocal preparing, sync_process
        if not env_usable or preparing:
            return False
        preparing = True
        refresh_run_controls()
        ready = False
        sync = run_sync
        while True:
            bottom.write("info", TEXT["preparing_env"])
            try:
                await asyncio.to_thread(sync, project, on_start=keep_sync_process)
                ready = True
            except UvNotFoundError:
                await show_error(page, TEXT["env_error_title"], TEXT["uv_not_found"])
            except SyncError as exc:
                if closing:
                    break
                for line in exc.output.splitlines():
                    bottom.write("err", line)
                bottom.expand()
                title = TEXT["env_error_title"]
                no = TEXT["close"]
                if await ask(page, title, TEXT["sync_failed"], yes=TEXT["recreate"], no=no):
                    sync = recreate
                    continue
            break
        sync_process = None
        preparing = False
        refresh_run_controls()
        return ready

    async def on_run(e: ft.Event) -> None:
        save()
        runner.stop()  # a running app locks files in .venv that uv may need to replace
        bottom.expand()
        bottom.write("info", TEXT["run_separator"].format(time=time.strftime("%H:%M:%S")))
        if await prepare_env():
            runner.start()
            refresh_run_controls()

    def on_stop(e: ft.Event) -> None:
        runner.stop()
        refresh_run_controls()

    run_button.on_click = on_run
    restart_button.on_click = on_run
    stop_button.on_click = on_stop

    toolbar = ft.Row(
        [
            ft.Button(TEXT["new_form"], on_click=on_new_form),
            open_menu,
            ft.Button(TEXT["save"], on_click=lambda e: save()),
            run_button,
            stop_button,
            restart_button,
            running_status,
            env_status,
        ]
    )

    palette_slot = build_palette(state)
    tree_slot = build_tree(state)
    design_slot = build_design_area(state)
    inspector_slot = build_inspector(state)

    page.add(
        toolbar,
        ft.Row(
            [
                ft.Column(
                    [
                        panel(TEXT["palette"], palette_slot, expand=True),
                        panel(TEXT["tree"], tree_slot, expand=True),
                    ],
                    width=220,
                ),
                panel(TEXT["design_area"], design_slot, expand=True),
                panel(TEXT["inspector"], inspector_slot, width=300),
            ],
            expand=True,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
        bottom.control,
    )

    def refresh_title() -> None:
        if state.form_path is None:
            page.title = TEXT["app_title"]
        else:
            star = " *" if state.dirty else ""
            page.title = f"{TEXT['app_title']} — {state.form_path.stem}{star}"
        page.update()

    state.listeners.append(refresh_title)

    def on_keyboard(e: ft.KeyboardEvent) -> None:
        if e.ctrl and e.key.upper() == "S":
            save()
        elif e.key == "Delete":
            try:
                state.delete_selected()
            except OperationError as exc:
                show_message(page, str(exc))

    page.on_keyboard_event = on_keyboard

    async def on_window_event(e: ft.WindowEvent) -> None:
        nonlocal closing
        if e.type == ft.WindowEventType.CLOSE and await can_discard():
            closing = True
            if sync_process is not None and sync_process.poll() is None:
                kill_tree(sync_process)  # don't keep the Studio alive waiting for uv
            runner.stop()
            await page.window.destroy()

    page.window.prevent_close = True
    page.window.on_event = on_window_event
    page.update()

    page.run_task(bottom.flush_loop)
    await open_form(project.main_form)
    await prepare_env()
