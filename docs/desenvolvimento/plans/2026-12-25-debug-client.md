# Debug Client Implementation Plan

**Goal:** a Flet-free module that runs the app under debugpy and talks to it.

**Architecture:** `AppRunner` keeps owning the process; `Debugger` owns the DAP connection and uses the runner. Message framing comes from `pylsp_jsonrpc.streams`.

**Spec:** `docs/desenvolvimento/specs/2026-12-25-debug-client-design.md`

## Global Constraints

- No Flet import in `debugger.py`; messages for the user only in `strings.py`.
- Nothing installed in the user's project; `debugpy` is a dependency of `pydei-studio`.
- Commits without attribution trailers.

## Review Focus

- Restart while paused: nothing from the old run reaches the callbacks.
- The app ends before the client connects: no hang, no misleading message.
- The app starts a child Python process: it must not freeze.
- Stop while paused: no process left.
- A non-ASCII path or value survives the round trip.

### Task 1: `AppRunner.start(debug=True)`

**Files:** `runner.py`, `pyproject.toml` (studio), `THIRD_PARTY_LICENSES.md`, `tests/test_runner.py`

**Produces:** `AppRunner.start(debug: bool = False)`, `AppRunner.debug_port: int | None`

- [x] Tests: the debug command waits for a client on `debug_port`; a plain start has `debug_port is None`
- [x] Implement, run, commit

### Task 2: `Debugger`

**Files:** `debugger.py`, `strings.py`, `tests/fake_dap.py`, `tests/test_debugger.py`

**Produces:**

- `Stop(reason: str, text: str, thread_id: int, path: Path | None, line: int)`, frozen dataclass
- `DebuggerGone(Exception)`
- `Debugger(runner, on_stopped, on_resumed, on_breakpoints)` with `start(breakpoints: dict[Path, list[int]], exceptions: Sequence[str] = ())`, `set_breakpoints(path, lines) -> Future`, `resume/pause/step_over/step_into/step_out() -> Future`, `request(command, **arguments) -> Future`, `stopped: Stop | None`

- [x] Tests with the fake server: timeout, refused request, lost connection, no connection, app ending early
- [x] Tests with debugpy: every case in the spec's "Testes"
- [x] Implement, run on 3.14 and 3.12, commit

### Task 3: Close

- [x] `docs/pendencias.md`, spec §13 item 40, `TAREFAS03.md`, `graphify update .`, PR to `develop`
