# Execução e console: plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Run, Stop e Restart do app pelo Studio, com a saída do app num console, num painel inferior com abas (RF-017, RNF-006).

**Architecture:**
- O `AppRunner`, sem Flet, lê o stdout e o stderr em threads e entrega cada linha a um callback.
- A janela põe as linhas numa fila. Uma tarefa assíncrona esvazia a fila a cada 100 ms, grava as linhas num `ConsoleBuffer` (Python puro) e as desenha no painel inferior.
- O runtime traz a janela do app para a frente só quando o Studio o executa (`PYDEI_STUDIO=1`).

**Tech Stack:** Python 3.12+, Flet 1.1.4 (`ft.Tabs`, `ft.TabBar`, `ft.TabBarView`, `ft.ListView`, `page.run_task`, `page.window.to_front()`, que é assíncrono), subprocess e threading, pytest.

**Spec:** `docs/desenvolvimento/specs/2026-12-08-run-console-design.md`

## Global Constraints

- `pydei.studio.runner`, `pydei.studio.console` e `pydei.studio.environment` não importam `flet`.
- Todo texto da interface fica em `pydei/studio/strings.py`, em inglês.
- O console guarda no máximo 5 000 linhas e descarta as mais antigas.
- A interface é redesenhada em lotes, no máximo uma vez a cada 100 ms.
- O ambiente do app recebe `PYTHONUNBUFFERED=1`, `PYTHONIOENCODING=utf-8` e `PYDEI_STUDIO=1`, e mantém o `VIRTUAL_ENV` do projeto.
- O `stop()` espera as threads de leitura por no máximo 2 s.
- RNF-006: a janela do app aparece em até 5 s, sem contar o `uv sync`.
- Commits sem `Co-Authored-By` ou outra atribuição ao Claude. Nunca usar `--no-verify`.
- Ao final, `uv run pytest`, `uv run ruff check .` e `uv run ruff format --check .` passam.

## Review Focus

- **App que escreve sem parar** (`while True: print(i)`): o Studio continua respondendo, e o console mantém só as últimas 5 000 linhas. Teste no Task 1 (limite) e verificação manual no Task 5.
- **Bytes inválidos em UTF-8 ou acentos no stdout**: viram caracteres de substituição, sem exceção na thread de leitura. Teste no Task 2.
- **Restart rápido, várias vezes**: nenhuma linha ou saída da execução antiga aparece depois do separador da nova. Teste no Task 2 (`test_restart_does_not_report_old_run`).
- **O usuário fecha a janela do app**: o indicador "Running" some, e o console mostra `Process exited with code N`. Teste no Task 2 (`on_exit` com o código) e verificação manual no Task 5.
- **Linha final sem `\n` e linhas com `\r\n`**: a última linha é entregue, sem `\r` no fim. Teste no Task 2.

---

### Task 1: Modelo do console

**Files:**
- Create: `packages/pydei-studio/src/pydei/studio/console.py`
- Test: `packages/pydei-studio/tests/test_console.py`

**Interfaces:**
- Produces:
  - `ConsoleBuffer(max_lines: int = 5000)`;
  - `.append(kind: str, text: str) -> None`, com `kind` em `{"out", "err", "info"}`;
  - `.clear() -> None`;
  - `.lines -> list[tuple[str, str]]`.

- [ ] **Step 1: Escrever os testes que falham**

```python
from pydei.studio.console import ConsoleBuffer

def test_keeps_last_lines():
    buf = ConsoleBuffer(max_lines=3)
    for i in range(5):
        buf.append("out", str(i))
    assert buf.lines == [("out", "2"), ("out", "3"), ("out", "4")]

def test_default_limit_is_5000():
    buf = ConsoleBuffer()
    for i in range(5001):
        buf.append("out", str(i))
    assert len(buf.lines) == 5000 and buf.lines[0] == ("out", "1")

def test_clear_and_kinds():
    buf = ConsoleBuffer()
    buf.append("err", "boom"); buf.append("info", "x")
    assert buf.lines == [("err", "boom"), ("info", "x")]
    buf.clear()
    assert buf.lines == []
```

- [ ] **Step 2:** `uv run pytest packages/pydei-studio/tests/test_console.py -v`. Esperado: FAIL, com `ModuleNotFoundError`.
- [ ] **Step 3: Implementar com `collections.deque(maxlen=max_lines)`.**
- [ ] **Step 4:** rodar o mesmo comando. Esperado: PASS.
- [ ] **Step 5: Commit** `feat(studio): add console buffer`.

### Task 2: Captura da saída no `AppRunner`

**Files:**
- Modify: `packages/pydei-studio/src/pydei/studio/runner.py`
- Test: `packages/pydei-studio/tests/test_runner.py`

**Interfaces:**
- Produces: `AppRunner(project_root: Path, python: Path, on_output: Callable[[str, str], None] = lambda s, l: None, on_exit: Callable[[int | None], None] = lambda c: None)`.
  - `on_output(stream, line)`: `stream` é `"stdout"` ou `"stderr"`, e `line` vem sem o fim de linha.
  - `on_exit(code)`: `code` é o código de saída do processo, ou `None` quando o fim veio de `stop()` (inclusive o `stop()` chamado por `start()`).
  - Os dois são chamados a partir de threads.
  - `start()`, `stop()` e `is_running()` mantêm as assinaturas atuais.

**Comportamento:**
- **`start()`:**
  - Chama `stop()` primeiro.
  - Abre o processo com `stdout=PIPE` e `stderr=PIPE`, e com o ambiente das Global Constraints.
  - Incrementa um contador de execução, `self._run`.
  - Inicia uma thread daemon por pipe. Cada uma lê com `for raw in pipe`, decodifica com `raw.decode("utf-8", errors="replace").rstrip("\r\n")` e chama `on_output`.
  - Inicia uma thread de espera, que faz `join` nas duas de leitura e depois `process.wait()`. Em seguida chama `on_exit(None if stopped else returncode)`.
- **`stop()`:**
  - Marca a execução atual como parada antes do `_kill_tree`.
  - Faz `join(timeout=2)` na thread de espera.
- **Callbacks atrasados:** toda chamada de callback confere se o `self._run` ainda é o da thread. Se não for, a chamada é descartada. Isso só acontece quando o `join` estourou os 2 s.

- [ ] **Step 1: Escrever os testes que falham** (helper `write_main(tmp_path, code)` que cria `src/main.py`; os callbacks vão para listas)

```python
def test_output_streams_and_exit_code(tmp_path):
    write_main(tmp_path, "import sys\nprint('olá')\nprint('bad', file=sys.stderr)\nsys.exit(3)\n")
    out, exits = [], []
    runner = AppRunner(tmp_path, PYTHON, lambda s, l: out.append((s, l)), exits.append)
    runner.start(); wait_until(lambda: exits)
    assert ("stdout", "olá") in out and ("stderr", "bad") in out
    assert exits == [3]

def test_crlf_and_last_line_without_newline(tmp_path):
    write_main(tmp_path, "import sys\nsys.stdout.buffer.write(b'a\\r\\nb')\n")
    # espera on_exit; assert as linhas de stdout == ["a", "b"]

def test_invalid_utf8_is_replaced(tmp_path):
    write_main(tmp_path, "import sys\nsys.stdout.buffer.write(b'\\xff\\n')\n")
    # assert stdout == ["�"]

def test_print_arrives_before_exit(tmp_path):
    # prova o PYTHONUNBUFFERED: print sem flush e depois sleep(30); a linha chega em menos de 5 s
    write_main(tmp_path, "import time\nprint('hi')\ntime.sleep(30)\n")
    # wait_until(lambda: ("stdout", "hi") in out, timeout=5); runner.stop()

def test_stop_reports_none(tmp_path):
    # sleep(30); start; stop -> exits == [None] logo depois de stop() retornar

def test_restart_does_not_report_old_run(tmp_path):
    # main imprime 'run' e dorme 30 s; start; espera 'run'; start de novo; espera o segundo 'run'; stop
    # assert exits == [None, None] e nenhum callback chegou depois do último stop()

def test_app_env(tmp_path):
    # main grava PYTHONUNBUFFERED, PYTHONIOENCODING e PYDEI_STUDIO num arquivo; assert "1", "utf-8", "1"
```

Os testes atuais de `test_runner.py` continuam passando sem mudança, porque os callbacks têm padrão.

- [ ] **Step 2:** `uv run pytest packages/pydei-studio/tests/test_runner.py -v`. Esperado: os testes novos FALHAM.
- [ ] **Step 3: Implementar como descrito acima.**
- [ ] **Step 4:** rodar o mesmo comando. Esperado: todos PASS.
- [ ] **Step 5: Commit** `feat(studio): capture the app's stdout and stderr`.

### Task 3: Sync com saída completa, `OSError` e cancelamento

**Files:**
- Modify: `packages/pydei-studio/src/pydei/studio/environment.py`
- Test: `packages/pydei-studio/tests/test_environment.py`

**Interfaces:**
- Produces:
  - `run_sync(project: Project, uv: str = "uv", on_start: Callable[[subprocess.Popen], None] = lambda p: None) -> None`;
  - `recreate(project, uv="uv", on_start=...)`, que repassa o `on_start`.
  - `SyncError.output` passa a ter o stderr inteiro do uv, sem o corte de 20 linhas. A constante `_OUTPUT_LINES` sai.

**Comportamento:**
- `run_sync` usa `subprocess.Popen(..., stdout=PIPE, stderr=PIPE)`, chama `on_start(process)` e depois `communicate()`.
- `FileNotFoundError` vira `UvNotFoundError`, como hoje. Qualquer outro `OSError` vira `SyncError(str(exc))`.
- Atenção: no Windows, um `cwd` inexistente também gera `FileNotFoundError` (`NotADirectoryError` também é `OSError`). Por isso o código confere `project.root.is_dir()` antes. Se a pasta não existe, sobe `SyncError` com a mensagem `f"project folder not found: {project.root}"`.
- Um processo encerrado pelo Studio, por `on_start` seguido de `kill()`, termina com código diferente de zero e sobe `SyncError`. A janela ignora esse erro quando está fechando.

- [ ] **Step 1: Escrever os testes que falham**

```python
def test_missing_project_folder_is_sync_error(tmp_path):
    with pytest.raises(SyncError):
        run_sync(Project(tmp_path / "gone", "x", tmp_path / "f"))

@needs_uv
def test_run_sync_failure_reports_full_stderr(tmp_path):  # substitui test_run_sync_failure_reports_stderr_tail
    (tmp_path / "pyproject.toml").write_text("[project\n", encoding="utf-8")
    with pytest.raises(SyncError) as info:
        run_sync(Project(tmp_path, "x", tmp_path / "f"))
    assert info.value.output.strip()

@needs_uv
def test_on_start_receives_process(tmp_path):
    (tmp_path / "pyproject.toml").write_text("[project\n", encoding="utf-8")
    seen = []
    with pytest.raises(SyncError):
        run_sync(Project(tmp_path, "x", tmp_path / "f"), on_start=seen.append)
    assert len(seen) == 1 and seen[0].poll() is not None
```

- [ ] **Step 2:** `uv run pytest packages/pydei-studio/tests/test_environment.py -v -m "not slow"`. Esperado: os novos FALHAM.
- [ ] **Step 3: Implementar.**
- [ ] **Step 4:** rodar o mesmo comando. Esperado: PASS.
- [ ] **Step 5: Commit** `feat(studio): full uv output, OSError handling and cancellable sync`.

### Task 4: Janela do app na frente, só sob o Studio

**Files:**
- Modify: `packages/pydei-runtime/src/pydei/runtime/app.py`
- Test: `packages/pydei-runtime/tests/test_app.py` (novo)

**Interfaces:**
- Produces: `async def bring_to_front(page) -> None` em `pydei.runtime.app`. Chama `await page.window.to_front()` só quando `os.environ.get("PYDEI_STUDIO") == "1"`.
- O `main` de `run()` chama `await bring_to_front(page)` logo depois de `page.add(...)` e antes do `on_load`.

- [ ] **Step 1: Escrever os testes que falham**, com um `page` falso:

```python
class FakeWindow:
    def __init__(self): self.calls = 0
    async def to_front(self): self.calls += 1

class FakePage:
    def __init__(self): self.window = FakeWindow()

def test_to_front_under_studio(monkeypatch):
    monkeypatch.setenv("PYDEI_STUDIO", "1")
    page = FakePage(); asyncio.run(bring_to_front(page))
    assert page.window.calls == 1

def test_no_to_front_outside_studio(monkeypatch):
    monkeypatch.delenv("PYDEI_STUDIO", raising=False)
    page = FakePage(); asyncio.run(bring_to_front(page))
    assert page.window.calls == 0
```

- [ ] **Step 2:** `uv run pytest packages/pydei-runtime/tests/test_app.py -v`. Esperado: FAIL, com `ImportError`.
- [ ] **Step 3: Implementar.**
- [ ] **Step 4:** rodar o mesmo comando. Esperado: PASS.
- [ ] **Step 5: Commit** `feat(runtime): bring the app window to the front when run from the Studio`.

### Task 5: Painel inferior, barra de ferramentas e fluxo

**Files:**
- Create: `packages/pydei-studio/src/pydei/studio/bottom_panel.py`
- Modify: `packages/pydei-studio/src/pydei/studio/window.py`, `packages/pydei-studio/src/pydei/studio/strings.py`

**Interfaces:**
- Consumes:
  - `ConsoleBuffer` (Task 1);
  - `AppRunner(..., on_output, on_exit)` (Task 2);
  - `run_sync`/`recreate(..., on_start)` e `SyncError.output` (Task 3).
- Produces: `class BottomPanel` em `bottom_panel.py`, com:
  - `.control: ft.Control`, que entra na janela;
  - `.write(kind: str, text: str) -> None`, que só enfileira e pode ser chamado de qualquer thread;
  - `.expand() -> None`;
  - `async .flush_loop() -> None`, que a janela inicia com `page.run_task`.

**Strings novas em `strings.py`:**

| Chave | Texto |
|---|---|
| `restart` | `"Restart"` |
| `running` | `"Running"` |
| `console` | `"Console"` |
| `clear` | `"Clear"` |
| `run_separator` | `"▶ Run {time}"` (com `time` em `HH:MM:SS`) |
| `process_exited` | `"Process exited with code {code}"` |
| `process_stopped` | `"Process stopped"` |
| `sync_failed` | passa a ser `"uv sync failed. See the console."` |

O `preparing_env` já existente também é escrito no console como `info`. O `app_running` sai, porque o indicador "Running" o substitui.

**Painel (Flet 1.1.4):**
- `ft.Tabs(length=1, content=ft.Column([header, ft.TabBarView(controls=[console_view], expand=True)]))`.
  - `header` é uma `ft.Row` com `ft.TabBar(tabs=[ft.Tab(label=TEXT["console"])])` expandido, mais um `IconButton` de limpar (`ft.Icons.DELETE_SWEEP`, com tooltip `clear`) e um `IconButton` de recolher/expandir (`ft.Icons.EXPAND_MORE`/`EXPAND_LESS`).
  - Uma aba nova é mais um `Tab` mais um item no `TabBarView`, com `length` ajustado.
- O `console_view` é um `ft.ListView(auto_scroll=True, spacing=0)` com um `ft.Text(selectable=True, font_family="Consolas", size=12)` por linha:
  - `err` com `color=ft.Colors.ERROR`;
  - `info` com `color=ft.Colors.ON_SURFACE_VARIANT` e `italic=True`.
- Aberto, o painel tem `height=200`. Recolhido, só o cabeçalho aparece (`TabBarView.visible=False`, altura automática).
- **Fila:**
  - `write` usa um `queue.SimpleQueue`.
  - O `flush_loop` faz `while True: await asyncio.sleep(0.1)` e esvazia a fila. Para cada item, grava no `ConsoleBuffer` e acrescenta o `Text`.
  - Em seguida, corta o começo de `console_view.controls` até ficar com `len(buffer.lines)` itens e chama `update()` uma vez.
  - O Clear limpa o buffer e os controles.

**Janela:**
- Layout: `page.add(toolbar, ft.Row([...], expand=True), panel.control)`.
- **Barra de ferramentas:**
  - Run, Stop e Restart (`ft.Icons.RESTART_ALT`);
  - indicador `ft.Row([ft.Icon(ft.Icons.CIRCLE, color=ft.Colors.GREEN, size=12), ft.Text(TEXT["running"])])`;
  - `env_status`, como já existe.
- Função `set_running(running: bool)`:
  - Run desabilitado com o app rodando, ou nas condições atuais (preparando, ambiente inutilizável);
  - Stop e Restart habilitados só com o app rodando;
  - indicador visível só com o app rodando.
- **Callbacks do runner:**
  - `on_output`: chama `panel.write("err" if stream == "stderr" else "out", line)`.
  - `on_exit(code)`: escreve `process_stopped` (quando `code is None`) ou `process_exited`. Depois agenda `set_running(False)` no loop, pela mesma fila: o `write` aceita o tipo especial `"exit"`, que o `flush_loop` trata chamando um callback `on_exit_flushed` passado no construtor. Assim a ordem com as linhas fica garantida.
- **`on_run`**, também usado pelo Restart:
  1. `save()`;
  2. `runner.stop()`;
  3. `panel.expand()`;
  4. `panel.write("info", run_separator)`;
  5. `prepare_env()`;
  6. `runner.start()` e `set_running(True)`.
- **`prepare_env`:**
  - Escreve `preparing_env` como `info` antes do sync.
  - Quando há `SyncError`, escreve cada linha de `exc.output` como `err`, chama `panel.expand()` e abre o diálogo curto com Recreate/Close.
  - Passa `on_start` guardando o processo em `sync_process`, e o limpa ao terminar.
- **Fechar a janela:**
  - Se `sync_process` estiver vivo, chama `_kill_tree` nele. Importe de `runner` renomeando para `kill_tree`, sem underscore, porque agora é usado fora do módulo. Atualize a chamada interna.
  - Depois, `runner.stop()` e `destroy()`, como hoje.
  - Quando o sync foi encerrado pelo fechamento, o `SyncError` que chega no `prepare_env` é ignorado (flag `closing`).
- Iniciar `page.run_task(panel.flush_loop)` antes de `open_form`.

- [ ] **Step 1: Implementar `bottom_panel.py`, as strings e as mudanças da janela.**
- [ ] **Step 2:** `uv run pytest` e `uv run ruff check . && uv run ruff format --check .`. Esperado: tudo passa.
- [ ] **Step 3: Verificação manual** com `uv run pydei-studio examples/hello`. Antes, acrescente temporariamente um `print` e um `1/0` num handler do exemplo, sem commitar:
  - Run mostra o separador, os `print` em tempo real e "Running";
  - o erro proposital aparece em vermelho, com o traceback;
  - Restart escreve `Process stopped` e um novo separador;
  - Stop escreve `Process stopped` e some o "Running";
  - fechar a janela do app escreve `Process exited with code 0` e some o "Running";
  - Clear limpa;
  - recolher e expandir funcionam;
  - um handler com `while True: print(i)` não trava o Studio.
  - Também conferir se a janela do app abre na frente do Studio.
- [ ] **Step 4: Commit** `feat(studio): console panel with Run, Stop and Restart`.

### Task 6: Teste de tempo de abertura (RNF-006)

**Files:**
- Create: `packages/pydei-studio/tests/test_startup_time.py`

**Interfaces:** Consumes `AppRunner` (Task 2).

- [ ] **Step 1: Escrever o teste**
  - Marcado `@pytest.mark.slow`.
  - Pulado quando `sys.platform != "win32"`, quando `"CI" in os.environ` ou quando `examples/hello/.venv` não existe. A mensagem do pulo diz para rodar `uv sync` em `examples/hello`.
  - Encontra a raiz do repositório subindo de `__file__` até achar `examples/hello`.
  - Executa `AppRunner(hello, venv_python(hello))`.
  - Mede, com `time.monotonic()`, até `ctypes.windll.user32.FindWindowW(None, "Main Window")` ser diferente de zero, verificando a cada 50 ms e com limite de 15 s.
  - Faz `runner.stop()` num `finally`.
  - `assert elapsed <= 5.0`, com o tempo na mensagem de falha.
- [ ] **Step 2:** `uv run pytest packages/pydei-studio/tests/test_startup_time.py -v -m slow -s`. Esperado: PASS, com o tempo medido anotado para o relatório de aceitação.
- [ ] **Step 3: Commit** `test(studio): measure app startup time (RNF-006)`.

### Task 7: Fechamento da tarefa

**Files:**
- Modify: `docs/desenvolvimento/especificacao-tecnica-do-prototipo.md` (§8.7), `docs/desenvolvimento/requisitos-do-projeto.md` (§23.1), `docs/pendencias.md`, `TAREFAS02.md`

- [ ] **Step 1: Atualizar o §8.7.**
  - A saída do app vai para o console do painel inferior, com stdout e stderr separados e o stderr destacado.
  - Há Run, Stop e Restart.
  - O app roda com `PYTHONUNBUFFERED=1`, `PYTHONIOENCODING=utf-8` e `PYDEI_STUDIO=1`.
  - Remeter ao design `specs/2026-12-08-run-console-design.md`.
- [ ] **Step 2: Acrescentar ao §23.1** as decisões: painel inferior recolhível com abas, console limitado a 5 000 linhas, `PYDEI_STUDIO` e `to_front`.
- [ ] **Step 3: Atualizar `docs/pendencias.md`.**
  - Retirar:
    - "Janela do app abre atrás do Studio", se a verificação manual confirmou;
    - "Fechar o Studio durante o sync espera o uv terminar";
    - "Diálogo de erro do sync sem rolagem";
    - "`OSError` do subprocess do uv".
  - Acrescentar:
    - redimensionar o painel inferior;
    - copiar várias linhas do console;
    - clicar num traceback para abrir o arquivo (tarefa 8);
    - o teste de tempo pulado no CI.
  - O item "Testes de interface com `flet test`" continua, marcado para a tarefa 6.
- [ ] **Step 4: Marcar a tarefa 3 como concluída em `TAREFAS02.md`.**
- [ ] **Step 5:** `uv run mkdocs build --strict`. Esperado: sem erros.
- [ ] **Step 6: Commit** `docs: close task 3 (run and console)`.
