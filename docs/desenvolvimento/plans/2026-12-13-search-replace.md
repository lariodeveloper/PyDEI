# Busca e substituição — plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Find/Replace do Monaco acessível pelo menu Edit e busca no projeto inteiro num painel da barra lateral, abrindo o resultado selecionado no editor.

**Architecture:** A busca é Python puro em `pydei.designer.search` (sem Flet, 100% de cobertura), percorrendo `list_tree` e lendo com `read_text_file`. A ponte do `CodeEditor` ganha `reveal` e `run_action`. O Studio ganha `search_panel.py`, um menu Edit e a lupa na barra de atividades.

**Tech Stack:** Python 3.12+/3.14, `re`, `threading`, Flet 1.1.4, Monaco 0.58 na extensão `pydei-editor`.

**Spec:** `docs/desenvolvimento/specs/2026-12-13-search-replace-design.md`

## Global Constraints

- `pydei.core` e `pydei.designer` nunca importam `flet`; ambos com 100% de cobertura de linha e ramo.
- Textos da interface só em `pydei/studio/strings.py`, em inglês.
- Nenhuma dependência nova; nada de executável externo.
- `MAX_RESULTS = 2000`; trecho cortado em linhas com mais de 200 caracteres, com "…" nas pontas.
- Coluna e tamanho do `Match` em unidades UTF-16, coluna e linha 1-based.
- Ações do Monaco: Find = `actions.find`, Replace = `editor.action.startFindReplaceAction`.
- Atalhos: Ctrl+F, Ctrl+H (Monaco), Ctrl+Shift+F (painel de busca); pausa de 300 ms antes de buscar.
- Commits sem `Co-Authored-By` nem outra atribuição ao Claude.

## Review Focus

1. **Regex que casa vazio em toda posição** (`x*`, `^`): não pode gerar um laço sem fim nem estourar a memória. Para em `MAX_RESULTS` com `truncado=True`. Teste na Task 1 (`test_empty_matches_respect_limit`).
2. **Arquivo apagado entre listar e ler:** é pulado, sem erro. Teste na Task 1 (`test_vanished_file_is_skipped`).
3. **Digitação rápida:** o resultado de uma busca antiga nunca substitui o de uma mais nova. O painel guarda um número de geração e descarta respostas velhas. Verificação na Task 3.
4. **`reveal` com linha ou coluna além do fim** (aba alterada depois da busca): não lança erro; a posição é limitada ao documento. Verificação scripted na Task 2.
5. **Arquivo CRLF e linha com emoji antes do achado:** a coluna não conta o `\r` e conta o emoji como 2. Teste na Task 1.

---

### Task 1: Busca no projeto (`pydei.designer.search`)

**Files:**
- Create: `packages/pydei-designer/src/pydei/designer/search.py`
- Modify: `packages/pydei-designer/src/pydei/designer/__init__.py` (exportar `MAX_RESULTS`, `Match`, `SearchError`, `compile_query`, `search_project`)
- Test: `packages/pydei-designer/tests/test_search.py`

**Interfaces:**
- Consumes: `list_tree(root) -> list[Entry]` (árvore: `Entry.path` absoluto, `is_dir`, `children`; a busca a achata em profundidade, na ordem dada), `read_text_file(path) -> TextFile`, `TextFileError`.
- Produces:
  ```python
  MAX_RESULTS = 2000
  class SearchError(Exception)
  @dataclass(frozen=True) class Match: path: Path; line: int; column: int; length: int; text: str
  def compile_query(query: str, case: bool, word: bool, regex: bool) -> re.Pattern[str]
  def search_project(root: Path, pattern: re.Pattern[str], cancel: threading.Event | None = None,
                     limit: int = MAX_RESULTS) -> tuple[list[Match], bool]
  ```

- [ ] **Step 1: Testes que falham** — em `test_search.py`, com arquivos em `tmp_path`:
  - `test_literal_escapes_metacharacters`: `compile_query("a.b(", False, False, False)` casa `"a.b("` e não `"axb("`.
  - `test_word_and_case`: com `word=True`, `"on"` não casa `"done"`; com `case=True`, `"On"` não casa `"on"`; com `case=False`, casa.
  - `test_invalid_regex_and_empty_query_raise`: `"("` com `regex=True` e `""` levantam `SearchError`.
  - `test_results_in_tree_order_with_positions`: `b/x.py` com `"a\nfoo bar foo\n"` e `a.py` com `"foo"`. Os resultados seguem a ordem de `list_tree`, `Match(line=2, column=1, length=3)` e `Match(line=2, column=9)`, e `text == "foo bar foo"`.
  - `test_skips_hidden_large_and_non_utf8`: os arquivos em `.venv/`, os ignorados pelo `.gitignore`, um de 1 MB + 1 byte e um com `b"\xff"` não aparecem.
  - `test_crlf_and_emoji_columns`: `"x\r\n😀 foo\r\n"` dá `line=2, column=4, length=3`.
  - `test_limit_truncates` (`limit=2` com 3 achados → 2 resultados e `True`) e `test_empty_matches_respect_limit` (`"x*"` com `limit=5` → 5 resultados e `True`).
  - `test_cancel_stops_between_files`: com um `Event` já setado, devolve `([], False)`.
  - `test_vanished_file_is_skipped`: monkeypatch de `read_text_file` para levantar `FileNotFoundError` em um arquivo; os outros aparecem.
  - `test_long_line_is_cut_around_match`: numa linha de 500 caracteres, o `text` tem no máximo 200 + 2 caracteres, contém o achado e começa ou termina com "…".
  - Sem teste novo de import do Flet: `packages/pydei-core/tests/test_boundaries.py` importa `pydei.designer`, que passa a exportar `search`.
- [ ] **Step 2:** `uv run pytest packages/pydei-designer/tests/test_search.py -q` — Expected: FAIL (`ModuleNotFoundError: pydei.designer.search`).
- [ ] **Step 3: Implementar.** `compile_query` conforme a spec: `re.MULTILINE` sempre e `re.error` → `SearchError(str(exc))`. `search_project`:
  - percorre os arquivos de `list_tree(root)`, descendo em `children`;
  - lê com `read_text_file` e pula `TextFileError` e `OSError`;
  - faz `pattern.finditer` em cada linha de `text.split("\n")`, tirando um `\r` final se houver;
  - converte a coluna com `len(line[:start].encode("utf-16-le")) // 2 + 1`, e o tamanho da mesma forma;
  - confere `cancel` antes de cada arquivo.
- [ ] **Step 4:** `uv run pytest packages/pydei-designer --cov=pydei.designer --cov-branch --cov-fail-under=100 -q` — Expected: PASS, 100%.
- [ ] **Step 5: Commit** — `git commit -m "feat(designer): project-wide text search"`

### Task 2: `reveal` e `run_action` na ponte

**Files:**
- Modify: `packages/pydei-editor/src/pydei/editor/control.py`, `packages/pydei-editor/src/pydei/editor/web/index.html`
- Test: `packages/pydei-editor/tests/test_control.py`

**Interfaces:**
- Produces: `async CodeEditor.reveal(uri: str, line: int, column: int, length: int) -> None` posta `{"type":"reveal","uri","line","column","length"}`; `async CodeEditor.run_action(action_id: str) -> None` posta `{"type":"action","id"}`.

- [ ] **Step 1: Testes que falham** — `test_reveal_posts` e `test_run_action_posts`, com o helper `_posted`, conferindo os dicionários exatos acima.
- [ ] **Step 2:** `uv run pytest packages/pydei-editor -q` — Expected: FAIL (`AttributeError`).
- [ ] **Step 3: Implementar.** Python: dois `_post`. `index.html`:
  - **`reveal`:** ignora `uri` desconhecido; mostra o documento se não for o atual. Limita a posição com `model.validatePosition` no início e no fim (`column + length`), depois `ed.setSelection`, `ed.revealRangeInCenter` e `ed.focus()`.
  - **`action`:** `const a = ed.getAction(id); if (a) { ed.focus(); a.run(); }`.
- [ ] **Step 4:** `uv run pytest packages/pydei-editor -q` — Expected: PASS.
- [ ] **Step 5: Cliente real.**
  - Compilar com `uv run python scripts/build_client.py`.
  - Rodar um script de verificação no scratchpad, como o `bridge.py` da tarefa 6: abrir um documento, `reveal` válido, `reveal(uri, 999, 999, 3)`, `run_action("actions.find")`, `run_action("nope")`, `reveal` com `uri` desconhecido.
  - Depois, `get_text` ainda responde (a página não quebrou).
  - Expected: todas as linhas PASS.
- [ ] **Step 6: Commit** — `git commit -m "feat(editor): reveal a range and run Monaco actions"`

### Task 3: Painel de busca e menu Edit no Studio

**Files:**
- Create: `packages/pydei-studio/src/pydei/studio/search_panel.py`
- Modify: `packages/pydei-studio/src/pydei/studio/main_window.py`, `packages/pydei-studio/src/pydei/studio/editor_area.py` (shortcut `ctrl+shift+f`), `packages/pydei-studio/src/pydei/studio/strings.py`
- Test: `packages/pydei-studio/tests/test_search_panel.py`

**Interfaces:**
- Consumes: Task 1 (`compile_query`, `search_project`, `SearchError`, `MAX_RESULTS`), Task 2 (`reveal`, `run_action`), `EditorArea.open(path, preview=True)`.
- Produces:
  - `SearchPanel(root: Path, on_open: Callable[[Match], Awaitable[None]])` com `control: ft.Control`, `async search(query: str) -> None` (usa as opções marcadas) e `focus()`.
  - `EditorArea(page, on_find_in_files: Callable[[], Awaitable[None]] | None = None)`: o shortcut `ctrl+shift+f` chama `on_find_in_files`.
  - Strings: `menu_edit="Edit"`, `find="Find"`, `replace="Replace"`, `find_in_files="Find in Files"`, `search="Search"`, `no_results="No results"`, `results_summary="{results} results in {files} files"`, `results_truncated="Showing the first {limit} results"`, `match_case="Match case"`, `whole_word="Whole word"`, `use_regex="Use regular expression"`.

- [ ] **Step 1: Testes que falham** (`test_search_panel.py`, sem página, chamando `await panel.search(...)` direto e olhando os textos dos controles):
  - `test_search_lists_grouped_results`: dois arquivos dão dois cabeçalhos com o caminho relativo em `/`, e o resumo diz `"3 results in 2 files"`.
  - `test_empty_query_clears_without_message`: depois de uma busca com resultados, `search("  ")` deixa a lista vazia e sem texto de erro.
  - `test_invalid_regex_shows_message`: com regex ligado, `"("` mostra a mensagem do `SearchError`.
  - `test_stale_result_is_dropped`: duas buscas disparadas juntas (`asyncio.gather`), a primeira com `search_project` monkeypatched e mais lento; só aparecem os resultados da segunda.
  - `test_click_opens_match`: clicar no resultado (chamar o handler do controle) chama `on_open` com o `Match`.
- [ ] **Step 2:** `uv run pytest packages/pydei-studio/tests/test_search_panel.py -q` — Expected: FAIL (`ModuleNotFoundError`).
- [ ] **Step 3: Implementar `SearchPanel`.**
  - **Campos:** `TextField` (o `on_change` reinicia um timer de 300 ms com `asyncio`; `on_submit` busca na hora) e três `IconButton` alternáveis (case, word, regex).
  - **Busca:** roda em `asyncio.to_thread(search_project, root, pattern, cancel)`. Uma busca nova seta o `cancel` da anterior e incrementa a geração; respostas de geração velha são descartadas.
  - **Lista:** grupos por arquivo, recolhíveis. Cada resultado mostra a linha e o trecho, com o achado em negrito (`ft.TextSpan`).
  - **Atualização:** `update()` protegido como o `_redraw` do `EditorArea`.
- [ ] **Step 4: Integrar na janela principal.**
  - A barra de atividades ganha a lupa, e `toggle_explorer` vira a escolha de painel: clicar no ícone do painel visível esconde a barra lateral.
  - O menu Edit fica entre File e Run, com Find, Replace e Find in Files.
  - Ctrl+Shift+F no `on_keyboard` e no shortcut do `EditorArea` mostra o painel de busca e chama `focus()`.
  - `on_open` faz `await editor.open(match.path, preview=True)` e, se a aba abriu, `await editor.editor.reveal(match.path.as_uri(), match.line, match.column, match.length)`.
- [ ] **Step 5:** `uv run ruff check . && uv run ruff format --check . && uv run pytest -q` — Expected: tudo verde.
- [ ] **Step 6: Verificação no Studio** (scratchpad com cópia de `examples/hello`):
  - o Studio abre sem erro no log;
  - um script como o `area.py` da tarefa 6, com `SearchPanel` e `EditorArea` no cliente real: buscar, clicar no primeiro resultado e conferir que a aba abriu.
  - Ctrl+F, Ctrl+H e Ctrl+Shift+F ficam para a verificação de quem usa (registrar no ledger).
- [ ] **Step 7: Commit** — `git commit -m "feat(studio): search panel and Edit menu"`

### Task 4: Fechamento

**Files:** `docs/desenvolvimento/requisitos-do-projeto.md` (§23.1, linha "Editor de código"), `docs/desenvolvimento/especificacao-tecnica-do-prototipo.md` (§13), `docs/pendencias.md`, `TAREFAS02.md`

- [ ] **Step 1: Decisões** — §23.1 e §13 item 25: busca no projeto em Python puro (`pydei.designer.search`, por linha, colunas em UTF-16, limite de 2000), Find/Replace do próprio Monaco pelo menu Edit.
- [ ] **Step 2: Pendências** — substituir em vários arquivos; filtros de inclusão e exclusão; buscar no texto não salvo; atualizar resultados sozinho; regex catastrófica (`(a+)+$`) prende a thread até terminar o arquivo (o cancelamento só age entre arquivos); o que a verificação revelar.
- [ ] **Step 3:** `TAREFAS02.md` — tarefa 7 "Concluída".
- [ ] **Step 4: Verificação completa**

```bash
uv run pytest
uv run pytest packages/pydei-core packages/pydei-designer --cov=pydei.core --cov=pydei.designer --cov-branch --cov-fail-under=100
uv run ruff check . && uv run ruff format --check .
NO_MKDOCS_2_WARNING=1 uv run --with mkdocs-material mkdocs build --strict
graphify update .
```
Expected: tudo verde.

- [ ] **Step 5: Commit** — `git commit -m "docs: close task 7 (search and replace)"`
