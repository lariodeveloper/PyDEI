# Diagnósticos: plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Objetivo:** os erros e avisos do pyflakes aparecem no Monaco, num contador em cada aba e numa aba Problems com os arquivos abertos, até 1 s depois do fim da digitação.

**Arquitetura:**
- `pydei.studio.problems` (sem Flet) guarda os diagnósticos de cada arquivo.
- O `EditorArea` recebe os `publishDiagnostics` já no loop do Flet. Ele pinta as marcas com `CodeEditor.set_markers` e redesenha as abas.
- O `BottomPanel` ganha a aba Problems.
- O `LanguageServer` avisa `on_reset` quando os diagnósticos deixam de valer.

**Tecnologias:** `python-lsp-server[pyflakes]` 1.15, Monaco `setModelMarkers` e Flet 1.1.4.

**Spec:** `docs/desenvolvimento/specs/2026-12-13-diagnostics-design.md`

## Restrições globais

- **Sem Flet:** nada em `problems.py` nem em `lsp.py` importa `flet`.
- **Posições:** no LSP e em `Problem`, linhas e colunas são em base 0 e as colunas em UTF-16. No Monaco e no `reveal`, são em base 1.
- **Severidade:** 1 é erro, 2 aviso, 3 informação e 4 dica. Diagnóstico sem severidade conta como erro.
- **Contagem:** `counts(uri)` devolve `(erros, demais)`.
- **Cores e ícones:**
  - número da aba em `ft.Colors.ERROR` se houver erro; senão, em `ft.Colors.SECONDARY`;
  - ícones `ft.Icons.ERROR_OUTLINE` para erro e `ft.Icons.WARNING_AMBER` para o resto.
- **Strings novas (`strings.py`, em inglês):**
  - `problems`: `"Problems"`;
  - `problems_count`: `"Problems ({count})"`;
  - `no_problems`: `"No problems in open files"`;
  - `problem_errors` / `problem_error`: `"{n} errors"` / `"1 error"`;
  - `problem_warnings` / `problem_warning`: `"{n} warnings"` / `"1 warning"`.
- **Commits:** em nome do dono, sem `Co-Authored-By` e sem atribuição ao Claude. Nunca usar `--no-verify`.
- **Testes:** `env -u VIRTUAL_ENV uv run pytest -q -p no:cacheprovider`. O `test_sync_creates_working_venv` é instável quando `VIRTUAL_ENV` vaza; rode-o sozinho se falhar.

## Pontos para a revisão

1. **Diagnóstico atrasado para uma aba já fechada.** Ele não pode recriar marcas nem itens em Problems. Teste `test_diagnostics_for_closed_tab_are_ignored` (Task 4).
2. **Uri com espaço ou acento.** Ele precisa casar com o `Path.as_uri()` da aba. Teste `test_uri_with_space_and_accent` (Task 1).
3. **Servidor que cai com problemas na tela.** As marcas e a lista somem e voltam quando ele reabre os documentos. Teste `test_reset_clears_everything` (Task 4), mais a verificação manual.
4. **Intervalo de várias linhas no clique de Problems.** O `reveal` recebe `length=1` e não um comprimento negativo. Teste `test_problem_click_reveals` (Task 4).
5. **Arquivo renomeado com problemas.** O uri antigo some da lista. Teste `test_rename_clears_old_uri` (Task 4).

---

### Task 1: dependência e `problems.py`

**Arquivos:**
- Modificar: `packages/pydei-studio/pyproject.toml` (`"python-lsp-server[pyflakes]>=1.15"`) e `uv.lock`.
- Criar: `packages/pydei-studio/src/pydei/studio/problems.py`.
- Teste: `packages/pydei-studio/tests/test_problems.py`.

**Interfaces:** esta task produz:

```python
@dataclass(frozen=True)
class Problem:
    path: Path; line: int; column: int; end_line: int; end_column: int; severity: int; message: str

def uri_path(uri: str) -> Path                 # Path(url2pathname(urlparse(uri).path))
class Problems:
    def set(self, uri: str, diagnostics: list[dict]) -> bool
    def clear(self, uri: str | None = None) -> bool
    def of(self, uri: str) -> list[Problem]
    def counts(self, uri: str) -> tuple[int, int]
    def all(self) -> list[Problem]             # ordenado por (str(path), line, column)
def summary(errors: int, others: int) -> str   # "2 errors, 1 warning"; "1 error"; "" quando 0, 0
```

- [ ] **Step 1: testes que falham.** Use `d(l, c, l2, c2, sev, msg)` para montar um diagnóstico LSP. `sev=None` omite a chave.
  - `test_set_and_counts`: `set(u, [erro, aviso, sem_severidade])` devolve `True` e `counts(u) == (2, 1)`. Um segundo `set` igual devolve `False`.
  - `test_of_converts_positions`: `of(u)[0]` tem `line`, `column`, `end_line`, `end_column` e `message` iguais aos do diagnóstico, e `path == uri_path(u)`.
  - `test_all_is_sorted`: com dois uris e linhas fora de ordem, `all()` vem ordenado por caminho, linha e coluna.
  - `test_clear_one_and_all`: `clear(u)` devolve `True` e esvazia só `u`; `clear()` esvazia tudo; `clear(u)` de algo vazio devolve `False`.
  - `test_empty_list_removes`: `set(u, [])` faz `u` sumir de `all()`, e `counts(u) == (0, 0)`.
  - `test_uri_with_space_and_accent`: `p = tmp_path / "pasta é" / "a b.py"`, e `uri_path(p.as_uri()) == p`.
  - `test_summary`: `summary(2, 1) == "2 errors, 1 warning"`, `summary(1, 0) == "1 error"`, `summary(0, 3) == "3 warnings"` e `summary(0, 0) == ""`.
- [ ] **Step 2:** `env -u VIRTUAL_ENV uv run pytest packages/pydei-studio/tests/test_problems.py -q -p no:cacheprovider`. Esperado: FAIL (ImportError).
- [ ] **Step 3: implementar.**
  - Troque a dependência, rode `uv lock` e `uv sync`, e confirme que o `pyflakes` entrou no lock.
  - Escreva `problems.py`, com as strings de `summary` em `strings.py`.
- [ ] **Step 4:** o mesmo comando. Esperado: PASS.
- [ ] **Step 5:** commit `feat(studio): pyflakes and the problems store`.

### Task 2: `on_reset` e latência medida com o `pylsp` real

**Arquivos:** `lsp.py`, `tests/fake_lsp.py`, `tests/test_lsp.py`.

**Interfaces:**
- Esta task produz `LanguageServer(..., on_reset: Callable[[], None] = lambda: None)`. O `on_reset` é chamado:
  - no fim de `stop()`, quando havia um servidor;
  - numa queda, antes do `on_status`.
  
  Ele roda na thread de quem para ou na thread de espera.
- O servidor falso ganha `test/publish`: ele envia a notificação `textDocument/publishDiagnostics` com os `params` recebidos e responde `null`.

- [ ] **Step 1: testes que falham.**
  - `test_notifications_reach_on_notification`: um `request("test/publish", {"uri": U, "diagnostics": []})` faz `on_notification` receber `("textDocument/publishDiagnostics", {"uri": U, "diagnostics": []})`.
  - `test_on_reset_on_stop_and_crash`:
    - com o servidor rodando, `stop()` chama `on_reset` uma vez;
    - `start()` seguido de `test/crash` chama `on_reset` antes da linha de status (a ordem é conferida numa lista compartilhada);
    - `stop()` sem servidor não chama `on_reset`.
  - `test_diagnostics_latency` (RNF-005, com o `pylsp` real):
    1. `LanguageServer(tmp_path, Path(sys.executable), on_notification=...)` guarda o horário de cada `publishDiagnostics` de `U`;
    2. abre `U` com `"x = 1\n"` e espera o primeiro publish;
    3. faz 20 vezes, alternando, `change(U, [{"text": "x = 1\nprint(y)\n"}])` (espera uma mensagem contendo `undefined name 'y'`) e `change(U, [{"text": "x = 1\n"}])` (espera lista vazia);
    4. mede o tempo do `change()` até o publish esperado, com 1,2 s entre edições;
    5. exige `sorted(tempos)[18] <= 1.0` (p95 de 20).
- [ ] **Step 2:** `env -u VIRTUAL_ENV uv run pytest packages/pydei-studio/tests/test_lsp.py -q -p no:cacheprovider`. Esperado: FAIL nos três testes novos.
- [ ] **Step 3: implementar.** O `on_reset` entra em `stop()` e em `_wait`; a desistência é um caso da queda. Adicione `test/publish` ao servidor falso. O publish é uma notificação do servidor: escreva-a direto com o writer do falso.
- [ ] **Step 4:** o mesmo comando, duas vezes. Esperado: PASS. O teste de latência leva cerca de 30 s.
- [ ] **Step 5:** commit `feat(studio): language server reset hook and diagnostics latency test`.

### Task 3: marcas no Monaco

**Arquivos:** `packages/pydei-editor/src/pydei/editor/control.py`, `web/index.html` e `tests/test_control.py`.

**Interfaces:** esta task produz `async CodeEditor.set_markers(uri: str, markers: list[dict]) -> None`, que posta `{"type": "markers", "uri": uri, "markers": markers}`. Os `markers` são diagnósticos LSP.

- [ ] **Step 1: teste que falha.** `test_set_markers_posts` usa `_posted(monkeypatch, lambda ed: ed.set_markers("file:///a.py", [diag]))` e espera `{"type": "markers", "uri": "file:///a.py", "markers": [diag]}`.
- [ ] **Step 2:** `env -u VIRTUAL_ENV uv run pytest packages/pydei-editor/tests/test_control.py -q -p no:cacheprovider`. Esperado: FAIL.
- [ ] **Step 3: implementar.**
  - **No Python:** acrescente `set_markers`.
  - **No `index.html`:** quando a mensagem é `type === 'markers'`, e só se `docs[m.uri]` existe, chame `monaco.editor.setModelMarkers(model, 'pydei', m.markers.map(toMarker))`.
    - `toMarker` tem `startLineNumber: r.start.line + 1`, `startColumn: r.start.character + 1`, `endLineNumber: r.end.line + 1`, `endColumn: r.end.character + 1`, `message` e `source`.
    - A severidade sai de `{1: Error, 2: Warning, 3: Info, 4: Hint}[sev ?? 1]` de `monaco.MarkerSeverity`.
    - O ramo `markers` vem **antes** do ramo genérico que ignora documentos fechados, ou passa por ele com a mesma checagem.
- [ ] **Step 4:** rode o teste (esperado: PASS). Depois, um roteiro descartável no scratchpad, como o da tarefa 9 (`edits.py`): abre um documento, chama `set_markers` com um erro na linha 2 e lê `monaco.editor.getModelMarkers` com um pedido temporário. Mais simples: tire um screenshot e confira o sublinhado. Anote o resultado no ledger.
- [ ] **Step 5:** commit `feat(editor): show diagnostics as Monaco markers`.

### Task 4: abas, aba Problems e ligação no Studio

**Arquivos:**
- `packages/pydei-studio/src/pydei/studio/editor_area.py`
- `bottom_panel.py`
- `main_window.py`
- `strings.py`
- Testes: `tests/test_editor_area.py` e `tests/test_bottom_panel.py`

**Interfaces:**
- **Consome:** `Problems`, `Problem`, `summary` e `uri_path` (Task 1), `on_reset` (Task 2) e `CodeEditor.set_markers` (Task 3).
- **`EditorArea`:**
  - `self.problems = Problems()`;
  - `self.on_problems: Callable[[], None] = lambda: None`, chamado depois de cada mudança na lista;
  - `async show_diagnostics(uri: str, diagnostics: list[dict]) -> None`: ignora uris sem aba. Se `problems.set` mudou algo, chama `set_markers`, redesenha e chama `on_problems`;
  - `async clear_diagnostics() -> None`: limpa tudo, chama `set_markers(uri, [])` em cada aba que tinha problemas, redesenha e chama `on_problems`;
  - `close`, `deleted` e `renamed` limpam o uri antigo e chamam `on_problems`;
  - `_chip` mostra o número (`errors + others`) quando é maior que 0, com cor e `tooltip=summary(...)`.
- **`BottomPanel`:**
  - segunda aba (`length=2`), com o rótulo `TEXT["problems"]` ou `TEXT["problems_count"]`;
  - conteúdo: um `ListView`;
  - `show_problems(problems: list[Problem], root: Path, on_open: Callable[[Problem], Awaitable[None]]) -> None` reconstrói a lista e o rótulo;
  - uma lista vazia mostra `TEXT["no_problems"]`;
  - o botão de limpar fica visível só com a aba Console ativa (`on_change` do `Tabs`).
- **`main_window`:**
  - **`on_notification(method, params)`:** só trata `textDocument/publishDiagnostics` e chama `page.run_task(studio.editor.show_diagnostics, params["uri"], params["diagnostics"])` quando `studio.editor` existe;
  - **`on_reset`:** chama `page.run_task(studio.editor.clear_diagnostics)`;
  - **`editor.on_problems`:** chama `bottom.show_problems(editor.problems.all(), project.root, open_problem)`;
  - **`open_problem(p)`:** faz `await editor.open(p.path, preview=False)` e, se a aba existe, `await editor.editor.reveal(p.path.as_uri(), p.line + 1, p.column + 1, length)`. O `length` é `p.end_column - p.column` quando `p.end_line == p.line` e esse valor é maior que 0; senão, 1.

- [ ] **Step 1: testes que falham** (o `FakeEditor` ganha `set_markers`, que registra as chamadas).
  - `test_diagnostics_mark_and_count`: depois de abrir `a.py` e chamar `show_diagnostics(uri, [erro, aviso])`:
    - o `FakeEditor` registrou `set_markers(uri, [erro, aviso])`;
    - `area.problems.counts(uri) == (1, 1)`;
    - `on_problems` foi chamado uma vez;
    - o chip da aba contém um `ft.Text("2")` com cor `ERROR`.
  - `test_diagnostics_for_closed_tab_are_ignored`: `show_diagnostics` de um uri sem aba não registra nada.
  - `test_close_and_delete_clear_problems`: fechar a aba deixa `problems.all() == []` e chama `on_problems`; o mesmo vale para `deleted`.
  - `test_rename_clears_old_uri`: depois de `renamed(a, b)`, `problems.of(a_uri) == []`.
  - `test_reset_clears_everything`: com problemas em duas abas, `clear_diagnostics()` faz `set_markers(uri, [])` nas duas e esvazia `problems`.
  - **`test_bottom_panel.py`:**
    - `test_problems_tab_lists_and_counts`: com dois `Problem`, o rótulo vira `"Problems (2)"`, a lista tem 2 itens, e um deles mostra `"a.py:3"` (caminho relativo ao `root`, linha + 1);
    - `test_problems_tab_empty`: com `[]`, o rótulo é `"Problems"` e a lista mostra `TEXT["no_problems"]`.
  - **`test_problem_click_reveals`** (em `test_bottom_panel.py`): disparar o `on_click` do item chama `on_open` com o `Problem`. O cálculo do `length` sai numa função pura `reveal_length(p: Problem) -> int`, em `problems.py`, testada com intervalo de uma linha (devolve `end_column - column`), de várias linhas (1) e vazio (1).
- [ ] **Step 2:** `env -u VIRTUAL_ENV uv run pytest packages/pydei-studio/tests/test_editor_area.py packages/pydei-studio/tests/test_bottom_panel.py packages/pydei-studio/tests/test_problems.py -q -p no:cacheprovider`. Esperado: FAIL nos testes novos.
- [ ] **Step 3: implementar.** `reveal_length` vai para `problems.py`, e o teste dela para `test_problems.py`.
- [ ] **Step 4:** o mesmo comando. Esperado: PASS. Depois, a suíte inteira com `ruff check .` e `ruff format --check .`. Esperado: tudo verde.
- [ ] **Step 5:** commit `feat(studio): diagnostics in the tabs and a Problems tab`.

### Task 5: verificação manual e fechamento

- [ ] **Step 1: verificação manual com `uv run pydei-studio <projeto>`.**
  1. Abrir o `main.py` e digitar `print(y)`. Em até cerca de 1 s, o sublinhado aparece, o contador na aba mostra 1 e a aba Problems mostra `Problems (1)` com a linha certa.
  2. Clicar no item leva à linha.
  3. Apagar o `print(y)` faz tudo sumir.
  4. Com o problema na tela, matar o `pylsp` faz as marcas sumirem e voltarem depois do reinício.
  5. Fechar a aba esvazia a lista.
  - Use screenshots, como na tarefa 9, e anote o que não deu para ver.
- [ ] **Step 2: documentação.**
  - **`docs/pendencias.md`**, seção "Studio: diagnósticos (tarefa 10)":
    - problemas de arquivos fechados;
    - regras do pyflakes sem configuração;
    - a medida de latência não inclui o Monaco;
    - itens não verificados;
    - as pendências da tarefa 9 que passaram para a 11.
  - **Requisitos §23.1:** linha "Diagnósticos".
  - **Spec §13:** item 29.
  - **`TAREFAS02.md`:** linha 10 como Concluída.
  - Depois, `uv run --group docs mkdocs build --strict` e `graphify update .`.
- [ ] **Step 3:** commit `docs: close task 10 (diagnostics)`.
