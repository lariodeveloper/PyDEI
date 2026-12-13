# Cliente do language server: plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Objetivo:** o Studio inicia o `pylsp` para o projeto aberto, mantém os documentos Python das abas sincronizados com ele, reinicia o servidor quando o processo cai e o encerra junto com o Studio.

**Arquitetura:**
- `pydei.studio.lsp` (sem Flet) tem a classe `LanguageServer`, que usa o `Endpoint` do `python-lsp-jsonrpc` sobre o stdio do `sys.executable -m pylsp`. O Jedi aponta para o `.venv` do projeto.
- O editor Monaco passa a emitir cada edição como evento `edit`, com mudanças no formato LSP.
- O `EditorArea` repassa abrir, editar, salvar, fechar e renomear ao `LanguageServer`.

**Tecnologias:**
- `python-lsp-server` 1.15 (com Jedi 0.20) e `python-lsp-jsonrpc`;
- Flet 1.1.4 e o cliente próprio em Dart (`pydei_editor`);
- Monaco 0.58.

**Spec:** `docs/desenvolvimento/specs/2026-12-13-language-server-client-design.md`

## Restrições globais

- Nada em `pydei.studio.lsp` importa `flet`.
- Nada é instalado no `.venv` do projeto. O `pylsp` roda com `sys.executable` do Studio.
- O Jedi recebe o caminho pela configuração `{"pylsp": {"plugins": {"jedi": {"environment": str(python)}}}}`, enviada em `workspace/didChangeConfiguration` logo depois de `initialized`.
- A sincronização é incremental, com posições LSP em base 0 e colunas em unidades UTF-16.
- **Valores fixos de reinício e encerramento:**
  - reinício 1 s depois de uma queda;
  - desiste depois de três quedas em 60 s;
  - `stop()` espera 2 s pela resposta do `shutdown` e mais 2 s pelo fim do processo, e depois chama `kill_tree`;
  - o buffer guarda as últimas 50 linhas do stderr.
- Só vão para o servidor os documentos com `language_for(name) == "python"`.
- Texto da interface em inglês, apenas em `strings.py`:
  - `lsp_restarting`: `"Language server stopped (exit {code}); restarting."`
  - `lsp_gave_up`: `"Language server keeps stopping; code intelligence is off until the project is synced again."`
- **Commits:** em nome do dono, sem `Co-Authored-By` e sem nenhuma atribuição ao Claude. Nunca usar `--no-verify`.
- **Testes:** `env -u VIRTUAL_ENV uv run pytest -q -p no:cacheprovider`. O `test_sync_creates_working_venv` é instável quando `VIRTUAL_ENV` vaza; se falhar, rode-o sozinho.

## Pontos para a revisão

1. **Edição feita numa aba em segundo plano.** Quando o designer insere um método ou o arquivo é recarregado do disco, o servidor recebe o novo conteúdo. A assinatura é por modelo no Monaco. Verificação manual na tarefa 4 (demo) e na tarefa 6; teste de `EditorArea` na tarefa 5.
2. **Digitação antes de o servidor ficar pronto.** As edições feitas durante `initialize` ou durante um reinício não se perdem: o `didOpen` sai com o texto guardado e atual. Teste `test_edits_before_ready_are_in_did_open` (tarefa 2).
3. **Studio fechado com o `pylsp` travado.** O Studio fecha em poucos segundos e não sobra processo. Teste `test_stop_kills_server_that_ignores_shutdown` (tarefa 3).
4. **Emoji e linhas CRLF.** O texto guardado continua igual ao do editor. Testes de `apply_changes` (tarefa 1).
5. **Sync que roda de novo com o servidor vivo.** O servidor é reiniciado, não duplicado: sobra um único processo. Teste `test_start_twice_restarts` (tarefa 3).

---

### Tarefa 1: dependência e `apply_changes`

**Arquivos:**
- Modificar: `packages/pydei-studio/pyproject.toml` (dependencies: `"python-lsp-server>=1.15"`) e `uv.lock` (`uv lock`).
- Criar: `packages/pydei-studio/src/pydei/studio/lsp.py`.
- Teste: `packages/pydei-studio/tests/test_lsp.py`.

**Interfaces:**
- Produz `apply_changes(text: str, changes: list[dict]) -> str`.
  - Cada mudança é `{"range": {"start": {"line", "character"}, "end": {...}}, "text"}` ou `{"text"}` (sem `range`, substitui tudo).
  - Linhas separadas por `\r\n`, `\n` ou `\r`. O caractere é contado em unidades UTF-16.

- [ ] **Passo 1: testes que falham**

```python
from pydei.studio.lsp import apply_changes

def _r(l1, c1, l2, c2):
    return {"start": {"line": l1, "character": c1}, "end": {"line": l2, "character": c2}}

def test_apply_insert_delete_replace():
    assert apply_changes("ab\ncd\n", [{"range": _r(1, 1, 1, 1), "text": "X"}]) == "ab\ncXd\n"
    assert apply_changes("ab\ncd\n", [{"range": _r(0, 1, 1, 1), "text": ""}]) == "ad\n"
    assert apply_changes("ab\ncd", [{"range": _r(0, 0, 1, 2), "text": "z\nw"}]) == "z\nw"

def test_apply_in_order():
    changes = [{"range": _r(0, 0, 0, 0), "text": "a"}, {"range": _r(0, 1, 0, 1), "text": "b"}]
    assert apply_changes("", changes) == "ab"

def test_apply_line_endings():
    assert apply_changes("a\r\nb", [{"range": _r(1, 0, 1, 1), "text": "B"}]) == "a\r\nB"
    assert apply_changes("a\rb", [{"range": _r(1, 1, 1, 1), "text": "!"}]) == "a\rb!"

def test_apply_utf16_columns():
    # 😀 is 2 UTF-16 units: character 2 is right after it
    assert apply_changes("😀x", [{"range": _r(0, 2, 0, 3), "text": "y"}]) == "😀y"

def test_apply_full_text():
    assert apply_changes("old", [{"text": "new"}]) == "new"

def test_apply_end_of_document():
    assert apply_changes("ab", [{"range": _r(0, 2, 0, 2), "text": "\n"}]) == "ab\n"
```

- [ ] **Passo 2:** `env -u VIRTUAL_ENV uv run pytest packages/pydei-studio/tests/test_lsp.py -q`. Esperado: FAIL (ImportError).
- [ ] **Passo 3: implementar.**
  - Adicione a dependência e rode `uv lock` e `uv sync`.
  - Escreva `apply_changes` em `lsp.py`, com a docstring do módulo citando a spec e dizendo "No Flet here".
  - **Abordagem:** converta (linha, caractere UTF-16) em índice de `str` e substitua. Os inícios de linha vêm de `re.finditer(r"\r\n|\r|\n", text)`. Dentro da linha, avance somando 2 para code points acima de U+FFFF.
- [ ] **Passo 4:** rode o mesmo comando. Esperado: PASS.
- [ ] **Passo 5:** `git add packages/pydei-studio/pyproject.toml uv.lock packages/pydei-studio/src/pydei/studio/lsp.py packages/pydei-studio/tests/test_lsp.py && git commit -m "feat(studio): language server dependency and LSP text edits"`

### Tarefa 2: `LanguageServer`, conversa e documentos

**Arquivos:**
- Modificar: `packages/pydei-studio/src/pydei/studio/lsp.py`.
- Criar: `packages/pydei-studio/tests/fake_lsp.py`, o servidor falso. É um script, não um teste, mas fica na pasta `tests`.
- Teste: `packages/pydei-studio/tests/test_lsp.py`.

**Interfaces:**
- Consome `apply_changes` (tarefa 1) e `kill_tree` (`pydei.studio.runner`).
- Produz:

```python
class ServerStopped(Exception): ...

class LanguageServer:
    def __init__(self, root: Path, python: Path,
                 on_notification: Callable[[str, dict], None] = lambda method, params: None,
                 on_status: Callable[[str], None] = lambda message: None,
                 command: list[str] | None = None) -> None   # padrão [sys.executable, "-m", "pylsp"]
    def start(self) -> None
    def stop(self) -> None
    def open(self, uri: str, text: str) -> None
    def change(self, uri: str, changes: list[dict]) -> None
    def save(self, uri: str) -> None
    def close(self, uri: str) -> None
    def rename(self, old_uri: str, new_uri: str) -> None
    def request(self, method: str, params: dict) -> concurrent.futures.Future
    def text(self, uri: str) -> str | None
    def is_running(self) -> bool
```

- **Servidor falso `fake_lsp.py`:**
  - Recebe como argumento o caminho de um arquivo JSON-lines (`argv[1]`) e grava ali cada mensagem recebida (`{"method", "params"}`), com flush.
  - Usa `JsonRpcStreamReader(sys.stdin.buffer)` e `JsonRpcStreamWriter(sys.stdout.buffer)`.
  - Responde `initialize` com `{"capabilities": {"textDocumentSync": 2}}` e `shutdown` com `null`. Termina no `exit`.
  - Responde `test/echo` com os `params`.
  - Sai com código 3 ao receber um `didOpen` cujo uri contém `crash`.
  - Com `--ignore-shutdown`, nunca responde ao `shutdown` e ignora o `exit`.
  - Com `--slow-init`, espera 0,5 s antes de responder ao `initialize`.

- [ ] **Passo 1: testes que falham.**
  - **Auxiliares:**
    - `_server(tmp_path, *flags)` cria `LanguageServer(tmp_path, Path("C:/venv/python.exe"), command=[sys.executable, FAKE, str(log), *flags])`;
    - `_messages(log)` lê o log;
    - `_wait(cond, timeout=5)` faz polling a cada 0,05 s.
  - **Testes:**
    - `test_handshake_order`: depois de `start()`, os métodos no log começam com `initialize`, `initialized`, `workspace/didChangeConfiguration`. Os `params` da configuração são `{"settings": {"pylsp": {"plugins": {"jedi": {"environment": "C:\\venv\\python.exe"}}}}}` (o `str()` do Path no Windows). O `initialize` traz `rootUri == tmp_path.as_uri()` e `processId == os.getpid()`.
    - `test_document_lifecycle`:
      - `open(u, "a\n")` gera um `didOpen` com `languageId "python"`, `version 1` e o texto;
      - `change(u, [insert "b" em 1:0])` gera um `didChange` com `version 2`, e `text(u) == "a\nb"`;
      - `save(u)` gera um `didSave`;
      - `close(u)` gera um `didClose`, e depois `text(u) is None`.
    - `test_rename_reopens_with_text`: `rename(u, v)` gera `didClose(u)` e depois `didOpen(v)` com o texto guardado.
    - `test_unknown_uri_is_ignored`: `change`, `save` e `close` de um uri não aberto não geram mensagem.
    - `test_open_same_uri_replaces`: um segundo `open(u, "x")` gera `didClose` e depois `didOpen` com `"x"`.
    - `test_edits_before_ready_are_in_did_open`: com `--slow-init`, chamar `open(u, "a")` e `change(u, ...)` logo depois de `start()`. O log tem exatamente um `didOpen(u)` com o texto final e nenhum `didChange` para u.
    - `test_request_round_trip`: `request("test/echo", {"x": 1}).result(5) == {"x": 1}`.
    - `test_stop_shuts_down`: `stop()` gera `shutdown` e depois `exit`. Depois, `is_running()` é falso e `stop()` de novo não falha.
    - `test_real_pylsp_completes` (integração): usa `LanguageServer(tmp_path, Path(sys.executable))` com o comando padrão. Abre `tmp_path / "m.py"` com `"import os\nos.pa"` e chama `request("textDocument/completion", {"textDocument": {"uri": u}, "position": {"line": 1, "character": 5}}).result(30)`. Algum `label` (ou `insertText`) dos itens contém `path`.
- [ ] **Passo 2:** `env -u VIRTUAL_ENV uv run pytest packages/pydei-studio/tests/test_lsp.py -q`. Esperado: FAIL nos testes novos.
- [ ] **Passo 3: implementar o `LanguageServer`.**
  - **Processo:** `subprocess.Popen(cmd, cwd=root, stdin=PIPE, stdout=PIPE, stderr=PIPE)`.
  - **Threads:**
    - uma chama `JsonRpcStreamReader(stdout).listen(endpoint.consume)`;
    - outra guarda as últimas 50 linhas do stderr num `deque`;
    - uma de espera faz `process.wait()`.
  - **Endpoint:** `Endpoint(dispatcher, writer.write)`. O `dispatcher` responde `workspace/configuration` com `[]` e repassa as notificações a `on_notification`.
  - **Estado de prontidão:** depois da resposta ao `initialize`, envie `initialized` e a configuração, mande o `didOpen` de todos os documentos guardados e marque o servidor como pronto.
  - **Edições antes de pronto:** `change` e os outros só atualizam o texto e a versão. As notificações de documento só saem quando o servidor está pronto.
  - **`request` antes de pronto:** espera a prontidão numa thread, ou encadeia o pedido para depois dela.
  - **Lock:** um `threading.Lock` protege `_docs: dict[str, list]` (uri → [texto, versão]) e o processo.
  - **`stop()`:** marca a parada intencional, segue a sequência `shutdown`/`exit` das restrições globais e depois chama `kill_tree`. Nunca lança exceção.
- [ ] **Passo 4:** mesmo comando. Esperado: PASS. O teste do `pylsp` real leva poucos segundos.
- [ ] **Passo 5:** `git add packages/pydei-studio/src/pydei/studio/lsp.py packages/pydei-studio/tests/fake_lsp.py packages/pydei-studio/tests/test_lsp.py && git commit -m "feat(studio): language server client with document sync"`

### Tarefa 3: quedas, reinício e encerramento firme

**Arquivos:** `lsp.py` e `test_lsp.py`.

**Interfaces:**
- **Queda:** quando o processo termina sem `stop()`, o cliente:
  1. falha os `Future` pendentes com `ServerStopped`;
  2. chama `on_status(TEXT["lsp_restarting"].format(code=código))`;
  3. reinicia depois de 1 s.
- **Desistência:** na terceira queda dentro de 60 s, o cliente chama `on_status(TEXT["lsp_gave_up"] + "\n" + as últimas linhas do stderr)` e não reinicia mais. O próximo `start()` zera a contagem.
- **`start()` com o servidor rodando:** para o servidor atual com `stop()` e inicia de novo.
- **Strings:** `lsp.py` importa as duas strings de `pydei.studio.strings`, que não importa Flet; confirme. As strings entram em `strings.py` nesta tarefa.
- **Atrasos parametrizáveis:** `RESTART_DELAY = 1.0`, `CRASH_WINDOW = 60.0`, `MAX_CRASHES = 3` e `SHUTDOWN_TIMEOUT = 2.0`, como constantes do módulo. Os testes usam `monkeypatch` para encurtar os atrasos.

- [ ] **Passo 1: testes que falham.**
  - `test_crash_restarts_and_reopens`:
    1. abrir `file:///ok.py`, `start()`, abrir `file:///crash.py`;
    2. o `on_status` recebe uma mensagem com `exit 3`;
    3. depois do reinício, o log da segunda execução tem `initialize`.
    - **Log por execução:** passe o caminho do log com `{n}`, e o servidor falso usa o primeiro nome livre.
  - `test_gives_up_after_three_crashes`: com `RESTART_DELAY=0.05`, abrir `crash.py` faz o servidor cair sempre. Depois de três quedas, `on_status` recebe a mensagem que começa com `TEXT["lsp_gave_up"]`, e `is_running()` fica falso.
  - `test_pending_request_fails_on_crash`: um pedido em andamento quando o servidor cai termina com `ServerStopped`.
  - `test_stop_kills_server_that_ignores_shutdown`: com `--ignore-shutdown` e `SHUTDOWN_TIMEOUT=0.3`, `stop()` volta em menos de 2 s, o processo morre e `on_status` não é chamado.
  - `test_start_twice_restarts`: dois `start()` seguidos deixam só um processo vivo. O primeiro `Popen` tem `poll() is not None`.
- [ ] **Passo 2:** rodar `test_lsp.py`. Esperado: FAIL nos testes novos.
- [ ] **Passo 3:** implementar na thread de espera. O reinício usa `threading.Timer(RESTART_DELAY, ...)`, cancelado por `stop()`.
- [ ] **Passo 4:** rodar `test_lsp.py`. Esperado: PASS. Rode duas vezes para pegar instabilidade de tempo.
- [ ] **Passo 5:** `git commit -am "feat(studio): restart the language server when it crashes"`, incluindo o `strings.py`.

### Tarefa 4: o editor emite as edições

**Arquivos:**
- `packages/pydei-editor/src/pydei/editor/web/index.html`
- `packages/pydei-editor/flutter/pydei_editor/lib/src/extension.dart`
- `packages/pydei-editor/src/pydei/editor/control.py`
- `packages/pydei-editor/tests/test_control.py`

**Interfaces:**
- **Produz:** `CodeEditor.on_edit: ft.ControlEventHandler["CodeEditor"] | None`. O `data` do evento é o JSON `{"uri": str, "changes": [{"range": {...}, "text": str}]}`, já em base 0.
- **`index.html`:**
  - Ao criar o modelo no `open`, assine `model.onDidChangeContent(e => post({type: 'edit', uri, changes: e.changes.map(toLsp)}))`.
  - `toLsp(c)` é `{range: {start: {line: c.range.startLineNumber - 1, character: c.range.startColumn - 1}, end: {line: c.range.endLineNumber - 1, character: c.range.endColumn - 1}}, text: c.text}`.
  - O evento é enviado sempre, inclusive durante `replacing`.
  - **No `rename`:** se o modelo for recriado, assine o novo com o novo uri. Se o modelo for mantido, a assinatura precisa ler o uri atual, por exemplo guardando o uri num objeto mutável.
- **Dart:** em `case "edit":`, faça `widget.control.triggerEvent("edit", jsonEncode({"uri": msg["uri"], "changes": msg["changes"]}))`.

- [ ] **Passo 1: teste que falha.** `test_on_edit_is_declared`: `CodeEditor(on_edit=handler).on_edit is handler`, e a docstring da classe menciona `on_edit`. Siga o estilo de `test_defaults_fill_asset_dirs`.
- [ ] **Passo 2:** `env -u VIRTUAL_ENV uv run pytest packages/pydei-editor/tests/test_control.py -q`. Esperado: FAIL.
- [ ] **Passo 3:** implementar as três camadas e recompilar o cliente com `uv run python scripts/build_client.py`. Esperado: o build termina sem erro.
- [ ] **Passo 4:** rodar o teste. Esperado: PASS. Depois, rode `uv run python -m pydei.editor.demo` com um handler de impressão temporário (não commitar) e confira que cada tecla imprime um `edit` com a posição certa. Se a demo não aceitar handlers, deixe essa verificação para o passo manual da tarefa 6.
- [ ] **Passo 5:** `git commit -am "feat(editor): emit LSP-shaped edit events"`

### Tarefa 5: o Studio liga o editor ao servidor

**Arquivos:**
- `packages/pydei-studio/src/pydei/studio/editor_area.py`
- `packages/pydei-studio/src/pydei/studio/window.py`
- `packages/pydei-studio/src/pydei/studio/main_window.py`
- Testes: `packages/pydei-studio/tests/test_editor_area.py` e `test_window.py`

**Interfaces:**
- **Consome:** o `LanguageServer` (tarefas 2 e 3) e `CodeEditor.on_edit` (tarefa 4).
- **`EditorArea`:** ganha `self.lsp = None` (qualquer objeto com `open`, `change`, `save`, `close` e `rename`) e `_on_edit(e)`. O auxiliar `_python(path) -> bool` usa `language_for(path.name) == "python"`.

  | Fluxo | Chamada ao servidor |
  |---|---|
  | `open` de documento novo | `lsp.open(uri, file.text)` |
  | `_on_edit` | `lsp.change(uri, changes)` |
  | `save` bem-sucedido | `lsp.save(uri)` |
  | `close`, aba de visualização substituída no `open`, `deleted` | `lsp.close(uri)` |
  | `renamed` | veja abaixo |

  - **`renamed`:** se as duas pontas são Python, `lsp.rename(old, new)`. Se só a antiga é Python, `close(old)`. Se só a nova é Python, `open(new, await editor.get_text(new))`.
  - Com `lsp is None`, nada acontece.
- **`Studio`:** ganha o campo `lsp: LanguageServer | None = None`. `close()` chama `self.lsp.stop()` (em `asyncio.to_thread`) antes de destruir as janelas.
- **`main_window`:**
  - cria `studio.lsp = LanguageServer(project.root, venv_python(project.root), on_status=lambda m: bottom.write("info", m))` junto do runner;
  - liga `editor.lsp = studio.lsp` depois de criar o `EditorArea`;
  - em `prepare_env`, quando `ready` é verdadeiro e o Studio não está fechando, chama `await asyncio.to_thread(studio.lsp.start)`.

- [ ] **Passo 1: testes que falham.**
  - **Auxiliar:** um `FakeLsp` que registra as chamadas.
  - **`test_editor_area.py`:**
    - `test_lsp_follows_python_tabs`: abrir `a.py` gera `open`; um `_on_edit` com `{"uri", "changes"}` gera `change`; salvar gera `save`; fechar gera `close`.
    - `test_lsp_ignores_non_python`: abrir `notes.txt` não gera chamada.
    - `test_lsp_preview_replacement_closes`: abrir `a.py` e depois `b.py` em preview gera `close(a)` e `open(b)`.
    - `test_lsp_rename_and_delete`: `a.py` → `b.py` gera `rename`; `b.py` → `b.txt` gera `close`; `deleted` gera `close`.
    - `test_lsp_none_is_fine`: os fluxos funcionam com `lsp = None`.
  - **`test_window.py`:** `test_close_stops_language_server`. `Studio.close()` com um lsp falso chama `stop()` uma vez.
- [ ] **Passo 2:** `env -u VIRTUAL_ENV uv run pytest packages/pydei-studio/tests/test_editor_area.py packages/pydei-studio/tests/test_window.py -q`. Esperado: FAIL nos testes novos.
- [ ] **Passo 3:** implementar.
- [ ] **Passo 4:** o mesmo comando. Esperado: PASS. Depois, rode a suíte inteira com `ruff check .` e `ruff format --check .`. Esperado: tudo verde.
- [ ] **Passo 5:** `git commit -am "feat(studio): keep the language server in sync with the editor tabs"`

### Tarefa 6: verificação manual e fechamento

**Arquivos:**
- `docs/pendencias.md`
- `docs/desenvolvimento/requisitos-do-projeto.md` (§23.1, nova linha)
- `docs/desenvolvimento/especificacao-tecnica-do-prototipo.md` (§13, novo item)
- `TAREFAS02.md` (linha 9: Concluída)

- [ ] **Passo 1: verificação manual com `uv run pydei-studio <projeto de teste>`.**
  1. O processo `pylsp` existe: `Get-CimInstance Win32_Process | ? CommandLine -match pylsp`.
  2. Digitar num `.py` não gera erro no console.
  3. Matar o `pylsp` pelo PID faz aparecer `Language server stopped (exit 1); restarting.` e um processo novo.
  4. Fechar o Studio não deixa nenhum `pylsp` vivo.
  5. Inserir um evento pelo designer não gera erro.
  - Anote o que não deu para verificar.
- [ ] **Passo 2: documentação.**
  - **`docs/pendencias.md`**, seção "Language server (tarefa 9)":
    - o Jedi executa o Python do projeto e os `.pth` dele (modo restrito, 0.4);
    - o `sys.executable -m pylsp` não funciona num Studio empacotado (0.5);
    - não há `didChangeWatchedFiles`;
    - o `black` vem instalado sem uso;
    - itens da verificação manual que não foram verificados.
  - **Requisitos §23.1:** linha "Language server", com o `pylsp` no ambiente do Studio e o Jedi apontado para o `.venv` do projeto, sincronização incremental, reinício limitado a três quedas em 60 s e o número da tarefa.
  - **Spec §13:** item correspondente.
  - **`TAREFAS02.md`:** linha 9 como Concluída.
  - Depois, `uv run --group docs mkdocs build --strict` e `graphify update .`.
- [ ] **Passo 3:** `git commit -am "docs: close task 9 (language server client)"`
