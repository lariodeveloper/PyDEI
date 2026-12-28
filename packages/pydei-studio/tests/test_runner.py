import socket
import sys
import threading
import time
from pathlib import Path

import pytest

from pydei.studio.runner import AppRunner

PYTHON = Path(sys.executable)


def test_start_and_stop(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text("import time\ntime.sleep(30)\n", encoding="utf-8")
    runner = AppRunner(tmp_path, PYTHON)
    assert not runner.is_running()
    runner.start()
    assert runner.is_running()
    runner.stop()
    time.sleep(0.2)
    assert not runner.is_running()
    runner.stop()  # stopping twice is harmless


def test_stop_also_ends_child_processes(tmp_path):
    # The Flet desktop client is a child process of the app; Stop must close it too.
    (tmp_path / "src").mkdir()
    pid_file = tmp_path / "child.pid"
    (tmp_path / "src" / "main.py").write_text(
        "import subprocess, sys, time\n"
        "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
        f"open({str(pid_file)!r}, 'w').write(str(child.pid))\n"
        "time.sleep(60)\n",
        encoding="utf-8",
    )
    runner = AppRunner(tmp_path, PYTHON)
    runner.start()
    for _ in range(100):
        if pid_file.exists() and pid_file.read_text():
            break
        time.sleep(0.1)
    child_pid = int(pid_file.read_text())
    runner.stop()
    time.sleep(0.5)
    assert not _alive(child_pid)


def _alive(pid: int) -> bool:
    import subprocess
    import sys

    if sys.platform == "win32":
        out = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True
        ).stdout
        return str(pid) in out
    import os

    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def test_start_uses_given_python(tmp_path):
    (tmp_path / "src").mkdir()
    out = tmp_path / "exe.txt"
    (tmp_path / "src" / "main.py").write_text(
        f"import sys\nopen({str(out)!r}, 'w').write(sys.executable)\n", encoding="utf-8"
    )
    runner = AppRunner(tmp_path, PYTHON)
    runner.start()
    runner._process.wait(timeout=10)
    assert Path(out.read_text()).resolve() == PYTHON.resolve()


def test_app_sees_the_project_venv(tmp_path, monkeypatch):
    # The Studio's VIRTUAL_ENV must not leak: Flet installs missing packages into it.
    monkeypatch.setenv("VIRTUAL_ENV", str(tmp_path / "studio-venv"))
    (tmp_path / "src").mkdir()
    out = tmp_path / "venv.txt"
    (tmp_path / "src" / "main.py").write_text(
        f"import os\nopen({str(out)!r}, 'w').write(os.environ['VIRTUAL_ENV'])\n", encoding="utf-8"
    )
    runner = AppRunner(tmp_path, PYTHON)  # <venv>/Scripts/python.exe -> VIRTUAL_ENV=<venv>
    runner.start()
    runner._process.wait(timeout=10)
    assert Path(out.read_text()) == PYTHON.parent.parent


def write_main(root: Path, code: str) -> None:
    (root / "src").mkdir(exist_ok=True)
    (root / "src" / "main.py").write_text(code, encoding="utf-8")


def wait_until(predicate, timeout: float = 10) -> None:
    end = time.monotonic() + timeout
    while not predicate():
        assert time.monotonic() < end, "timed out"
        time.sleep(0.05)


def recording_runner(root: Path):
    out: list[tuple[str, str]] = []
    exits: list[int | None] = []
    runner = AppRunner(root, PYTHON, lambda s, line: out.append((s, line)), exits.append)
    return runner, out, exits


def test_output_streams_and_exit_code(tmp_path):
    write_main(tmp_path, "import sys\nprint('olá')\nprint('bad', file=sys.stderr)\nsys.exit(3)\n")
    runner, out, exits = recording_runner(tmp_path)
    runner.start()
    wait_until(lambda: exits)
    assert ("stdout", "olá") in out
    assert ("stderr", "bad") in out
    assert exits == [3]


def test_crlf_and_last_line_without_newline(tmp_path):
    write_main(tmp_path, "import sys\nsys.stdout.buffer.write(b'a\\r\\nb')\n")
    runner, out, exits = recording_runner(tmp_path)
    runner.start()
    wait_until(lambda: exits)
    assert [line for s, line in out if s == "stdout"] == ["a", "b"]


def test_invalid_utf8_is_replaced(tmp_path):
    write_main(tmp_path, "import sys\nsys.stdout.buffer.write(b'\\xff\\n')\n")
    runner, out, exits = recording_runner(tmp_path)
    runner.start()
    wait_until(lambda: exits)
    assert out == [("stdout", "�")]


def test_print_arrives_before_exit(tmp_path):
    write_main(tmp_path, "import time\nprint('hi')\ntime.sleep(30)\n")
    runner, out, exits = recording_runner(tmp_path)
    runner.start()
    try:
        wait_until(lambda: ("stdout", "hi") in out, timeout=5)
    finally:
        runner.stop()


def test_stop_reports_none(tmp_path):
    write_main(tmp_path, "import time\ntime.sleep(30)\n")
    runner, out, exits = recording_runner(tmp_path)
    runner.start()
    runner.stop()
    assert exits == [None]


def test_restart_does_not_report_old_run(tmp_path):
    write_main(tmp_path, "import time\nprint('run')\ntime.sleep(30)\n")
    runner, out, exits = recording_runner(tmp_path)
    runner.start()
    wait_until(lambda: out == [("stdout", "run")])
    runner.start()
    wait_until(lambda: len(out) == 2)
    runner.stop()
    seen = (list(out), list(exits))
    time.sleep(0.5)
    assert exits == [None, None]
    assert (out, exits) == seen


def test_app_env(tmp_path):
    result = tmp_path / "env.txt"
    write_main(
        tmp_path,
        "import os\n"
        f"open({str(result)!r}, 'w').write(','.join(os.environ.get(k, '') for k in "
        "('PYTHONUNBUFFERED', 'PYTHONIOENCODING', 'PYDEI_STUDIO')))\n",
    )
    runner, out, exits = recording_runner(tmp_path)
    runner.start()
    wait_until(lambda: exits)
    assert result.read_text() == "1,utf-8,1"


def test_app_does_not_inherit_the_studio_client(tmp_path, monkeypatch):
    monkeypatch.setenv("FLET_VIEW_PATH", str(tmp_path / "studio-client"))
    result = tmp_path / "view.txt"
    write_main(
        tmp_path,
        f"import os\nopen({str(result)!r}, 'w').write(os.environ.get('FLET_VIEW_PATH', '-'))\n",
    )
    runner, out, exits = recording_runner(tmp_path)
    runner.start()
    wait_until(lambda: exits)
    assert result.read_text() == "-"


def test_start_failure_is_reported(tmp_path):
    lines: list = []
    missing = tmp_path / ".venv" / "Scripts" / "python.exe"
    runner = AppRunner(tmp_path, missing, on_output=lambda *line: lines.append(line))
    runner.start()
    assert not runner.is_running()
    [(stream, text)] = lines
    assert stream == "stderr" and str(missing) in text


def test_runs_the_chosen_script(tmp_path):
    out = tmp_path / "out.txt"
    (tmp_path / "tool.py").write_text(f"open({str(out)!r}, 'w').write('tool')\n", encoding="utf-8")
    runner = AppRunner(tmp_path, PYTHON)
    runner.script = "tool.py"
    runner.start()
    runner._process.wait(timeout=10)
    assert out.read_text() == "tool"


def test_debug_run_waits_for_the_debugger(tmp_path):
    # RF-018: the script must not run before the Studio has sent its breakpoints.
    write_main(tmp_path, "print('ran')\n")
    runner, out, exits = recording_runner(tmp_path)
    runner.start(debug=True)
    try:
        wait_until(lambda: _listening(runner.debug_port), timeout=20)
        time.sleep(0.5)
        assert runner.is_running()
        assert out == []  # no warning from debugpy in the user's console either
    finally:
        runner.stop()
    assert exits == [None]


def test_plain_run_has_no_debug_port(tmp_path):
    write_main(tmp_path, "pass\n")
    runner, out, exits = recording_runner(tmp_path)
    runner.start(debug=True)
    runner.start()
    assert runner.debug_port is None
    wait_until(lambda: exits == [None, 0])


def _listening(port: int) -> bool:
    try:
        socket.create_connection(("127.0.0.1", port), 0.1).close()
    except OSError:
        return False
    return True


# Closing the app like the X of its window

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="asks the window to close")
WINDOW = """
import tkinter
root = tkinter.Tk()
root.after(100, lambda: print("ready"))
{setup}
root.mainloop()
print("saved")
"""


def start_window(root: Path, setup: str = ""):
    write_main(root, WINDOW.format(setup=setup))
    runner, out, exits = recording_runner(root)
    runner.start()
    try:
        # the first Tk window on a cold CI machine took more than 10 s
        wait_until(lambda: ("stdout", "ready") in out, timeout=60)
    except AssertionError:
        runner.stop()
        pytest.fail(f"no window; output: {out}, exit: {exits}")
    return runner, out, exits


@windows_only
def test_stop_lets_the_app_finish(tmp_path):
    runner, out, exits = start_window(tmp_path)
    runner.stop()
    assert ("stdout", "saved") in out
    assert exits == [None]


@windows_only
def test_stop_ends_an_app_that_does_not_close(tmp_path, monkeypatch):
    monkeypatch.setattr("pydei.studio.runner.CLOSE_GRACE", 0.5)
    runner, out, exits = start_window(tmp_path, "root.protocol('WM_DELETE_WINDOW', lambda: None)")
    runner.stop()
    assert not runner.is_running()
    assert ("stdout", "saved") not in out
    assert any(s == "stderr" and "did not close" in line for s, line in out)
    assert exits == [None]


@windows_only
def test_second_stop_does_not_wait(tmp_path):
    asked = "root.protocol('WM_DELETE_WINDOW', lambda: print('asked'))"
    runner, out, exits = start_window(tmp_path, asked)
    first = threading.Thread(target=runner.stop)
    first.start()
    wait_until(lambda: ("stdout", "asked") in out)
    began = time.monotonic()
    runner.stop()
    first.join()
    assert time.monotonic() - began < 3
    assert not any("did not close" in line for _, line in out)


@windows_only
def test_paused_app_is_ended_at_once(tmp_path):
    runner, out, exits = start_window(tmp_path)
    runner.is_paused = lambda: True
    runner.stop()
    assert not runner.is_running()
    assert ("stdout", "saved") not in out


@windows_only
def test_app_without_a_window_is_ended_at_once(tmp_path):
    write_main(tmp_path, "import time\nprint('ready')\ntime.sleep(30)\n")
    runner, out, exits = recording_runner(tmp_path)
    runner.start()
    wait_until(lambda: out)
    began = time.monotonic()
    runner.stop()
    assert time.monotonic() - began < 3
    assert out == [("stdout", "ready")]


def test_arguments_variables_and_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("PYDEI_PROBE", "studio")
    code = "import os, sys\nprint(sys.argv[1:], os.getcwd(), os.environ['PYDEI_PROBE'])\n"
    write_main(tmp_path, code)
    data = tmp_path / "data"
    data.mkdir()
    runner, out, exits = recording_runner(tmp_path)
    runner.args, runner.env, runner.folder = ["a b", "--x"], {"PYDEI_PROBE": "app"}, data
    runner.start()
    wait_until(lambda: exits)
    assert out == [("stdout", f"['a b', '--x'] {data} app")]


def test_an_app_that_ends_by_itself_during_stop_keeps_its_code(tmp_path, monkeypatch):
    go = tmp_path / "go"
    write_main(
        tmp_path,
        "import pathlib, sys, time\n"
        "while not pathlib.Path('go').exists():\n    time.sleep(0.01)\n"
        "sys.exit(3)\n",
    )

    def too_late(process):
        go.touch()
        process.wait()
        time.sleep(0.2)  # the exit is seen before anyone knows who ended the app
        return False

    monkeypatch.setattr("pydei.studio.runner._ask_to_close", too_late)
    runner, out, exits = recording_runner(tmp_path)
    runner.start()
    runner.stop()
    assert exits == [3]


def test_a_module_runs_without_what_is_for_the_script(tmp_path):
    (tmp_path / "tool.py").write_text(
        "import os, sys\nprint(sys.argv[1:], os.getcwd(), os.environ.get('PYDEI_PROBE'))\n",
        encoding="utf-8",
    )
    runner, out, exits = recording_runner(tmp_path)
    runner.args, runner.env, runner.folder = ["x"], {"PYDEI_PROBE": "app"}, tmp_path.parent
    runner.start(module=["tool", "--quiet"])
    wait_until(lambda: exits)
    assert out == [("stdout", f"['--quiet'] {tmp_path} None")]
