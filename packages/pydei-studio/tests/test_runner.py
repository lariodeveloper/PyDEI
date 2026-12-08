import sys
import time
from pathlib import Path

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
    python = tmp_path / ".venv" / "Scripts" / "python.exe"
    python.parent.mkdir(parents=True)
    python.write_bytes(Path(sys.executable).read_bytes())
    runner = AppRunner(tmp_path, python)
    runner.start()
    runner._process.wait(timeout=10)
    assert Path(out.read_text()) == tmp_path / ".venv"
