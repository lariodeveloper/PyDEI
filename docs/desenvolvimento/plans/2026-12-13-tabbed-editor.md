# Editor com abas: plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** abas de edição na janela principal (prévia como no VS Code), com um único Monaco e um *model* por aba, salvar preservando BOM e quebra de linha, detecção de mudanças no disco e Save / Don't Save / Cancel.

**Architecture:** leitura/escrita de texto em `pydei.designer.textfile` (sem Flet, 100%); regras de abas em `pydei.studio.tabs` (sem Flet); o `CodeEditor` passa a trabalhar com documentos por `uri`; `pydei.studio.editor_area` junta tudo na interface e substitui o visualizador da tarefa 5.

**Tech Stack:** Python 3.12/3.14, Flet 1.1.4, extensão `pydei-editor` (Dart + Monaco 0.58 em WebView2), pytest, ruff.

**Spec:** `docs/desenvolvimento/specs/2026-12-13-tabbed-editor-design.md`

## Global Constraints

- `pydei.core` e `pydei.designer` nunca importam `flet`; 100% de linhas e ramos nos dois.
- Textos de interface em inglês, só em `pydei/studio/strings.py`.
- Limite de arquivo: 1 048 576 bytes; só UTF-8 (com ou sem BOM).
- Quebra de linha: CRLF se o arquivo tem algum `\r\n`, senão LF. O Monaco sempre recebe e devolve texto com `\n`.
- Salvar só grava abas alteradas (`dirty`); abrir e salvar sem editar não toca no arquivo.
- Commits em inglês, sem `Co-Authored-By` nem outra atribuição ao Claude. Nunca `--no-verify`.
- Depois de mudar Dart ou `web/index.html`: `uv run python scripts/build_client.py`.

## Review Focus

1. **Save numa aba sem alterações** (inclusive arquivo com quebras misturadas): não grava nada. Teste na Task 2 (`dirty_tabs` só devolve alteradas) e verificação na Task 5.
2. **Arquivo vazio e arquivo sem quebra no fim**: ler e gravar devolve os mesmos bytes. Teste na Task 1.
3. **Mesmo arquivo pedido com outra caixa** (`Main.py` × `main.py` no Windows): ativa a aba existente, não abre outra. Teste na Task 2.
4. **Gravar quando a pasta sumiu**: `write_text_file` levanta `OSError`; a aba continua alterada e o usuário vê a mensagem. Teste na Task 1 (a exceção) e verificação na Task 4.
5. **Recarregar um arquivo que, fora do Studio, passou de 1 MB ou deixou de ser UTF-8**: `TextFileError` com mensagem; a aba continua aberta com o texto anterior. Teste na Task 1 e verificação na Task 4.

---

### Task 1: Arquivo de texto em disco

**Files:**
- Create: `packages/pydei-designer/src/pydei/designer/textfile.py`; exportar em `packages/pydei-designer/src/pydei/designer/__init__.py`
- Test: `packages/pydei-designer/tests/test_textfile.py`

**Interfaces:**
- Produces:
  - `MAX_BYTES = 1_048_576`
  - `class TextFileError(Exception)` com mensagens `"{name} is larger than 1 MB"` e `"{name} is not UTF-8 text"`
  - `Signature = tuple[int, int]` (`mtime_ns`, `size`)
  - `@dataclass(frozen=True) class TextFile: text: str; bom: bool; eol: str; signature: Signature`
  - `read_text_file(path: Path) -> TextFile` (`OSError` passa adiante)
  - `write_text_file(path: Path, text: str, bom: bool, eol: str) -> Signature`
  - `disk_signature(path: Path) -> Signature | None`

- [ ] **Step 1: Testes**

```python
@pytest.mark.parametrize("raw", [b"", b"x", b"a\nb\n", b"a\r\nb\r\n", b"\xef\xbb\xbfa\r\nb", "ç\n".encode()])
def test_round_trip_is_byte_identical(tmp_path, raw): ...  # Review focus 2: read, write back, same bytes

def test_read_normalizes_crlf_and_strips_bom(tmp_path):  # text "a\nb", bom True, eol "\r\n"
def test_mixed_line_endings_become_crlf(tmp_path):  # b"a\r\nb\nc" -> eol "\r\n"; written back b"a\r\nb\r\nc"
def test_too_large(tmp_path):  # MAX_BYTES + 1 bytes -> TextFileError "big.txt is larger than 1 MB"
def test_not_utf8(tmp_path):  # b"\xff" -> TextFileError "x.txt is not UTF-8 text"  (Review focus 5)
def test_signature_changes_on_write(tmp_path):  # disk_signature before != after write; equals returned value
def test_disk_signature_missing(tmp_path):  # -> None
def test_write_to_missing_folder_raises(tmp_path):  # Review focus 4: OSError
```

- [ ] **Step 2: Rodar e ver falhar** — `uv run pytest packages/pydei-designer/tests/test_textfile.py -v` → FAIL (`ModuleNotFoundError`)
- [ ] **Step 3: Implementar** — ler bytes (`path.stat().st_size` antes de ler, para recusar sem carregar); `bom = raw.startswith(codecs.BOM_UTF8)`; decodificar `utf-8` estrito; `eol = "\r\n" if "\r\n" in text else "\n"`; `text.replace("\r\n", "\n")`. Gravar com `write_bytes` (sem tradução de quebra).
- [ ] **Step 4: Rodar com cobertura** — `uv run pytest packages/pydei-core packages/pydei-designer --cov=pydei.core --cov=pydei.designer --cov-branch --cov-fail-under=100 -q` → PASS, 100%
- [ ] **Step 5: Commit** — `git commit -m "feat(designer): read and write text files keeping BOM and line endings"`

### Task 2: Regras das abas

**Files:**
- Create: `packages/pydei-studio/src/pydei/studio/tabs.py`
- Test: `packages/pydei-studio/tests/test_tabs.py`

**Interfaces:**
- Consumes: `Signature` (Task 1).
- Produces:
  - `@dataclass class Tab: path: Path; preview: bool = True; dirty: bool = False; read_only: bool = False; bom: bool = False; eol: str = "\n"; signature: Signature | None = None; deleted: bool = False`
  - `class TabSet:` atributos `tabs: list[Tab]`, `active: Tab | None`; métodos:
    - `find(path: Path) -> Tab | None`
    - `open(path: Path, preview: bool = True) -> tuple[Tab, Tab | None]`: devolve `(aba, aba_substituída)`; a substituída é a prévia anterior, que a interface fecha no Monaco.
    - `pin(path: Path) -> None`
    - `set_dirty(path: Path, dirty: bool) -> None` (dirty True fixa)
    - `close(path: Path) -> Tab | None` (devolve a nova ativa)
    - `rename(old: Path, new: Path) -> list[tuple[Path, Path]]` (pares antigo→novo de todas as abas em `old` ou dentro dela)
    - `remove(paths: list[Path]) -> list[Tab]` (abas cujo arquivo é um dos caminhos ou está dentro deles)
    - `dirty_tabs() -> list[Tab]`

- [ ] **Step 1: Testes**

```python
def test_open_creates_preview_and_activates()
def test_second_preview_replaces_first()        # returns the replaced tab; only one tab left
def test_open_existing_activates_it()
def test_open_existing_with_other_case()        # Review focus 3: Path("x/Main.py") finds Path("x/main.py") (skip off Windows)
def test_open_pinned_does_not_replace_preview() # preview=False -> new pinned tab, preview stays
def test_editing_pins()                         # set_dirty(True) -> preview False
def test_pin()
def test_new_tab_goes_after_active()
def test_close_activates_right_then_left()
def test_close_last_returns_none()
def test_rename_file_and_folder()               # folder rename moves every tab inside
def test_remove_file_and_folder()
def test_dirty_tabs_only_dirty()                # Review focus 1
```

- [ ] **Step 2: Rodar e ver falhar** — `uv run pytest packages/pydei-studio/tests/test_tabs.py -v` → FAIL
- [ ] **Step 3: Implementar `TabSet`**
- [ ] **Step 4: Rodar e ver passar** — mesmo comando → PASS
- [ ] **Step 5: Commit** — `git commit -m "feat(studio): tab rules with a preview tab"`

### Task 3: Documentos no `CodeEditor`

**Files:**
- Modify: `packages/pydei-editor/src/pydei/editor/control.py`, `packages/pydei-editor/src/pydei/editor/web/index.html`, `packages/pydei-editor/flutter/pydei_editor/lib/src/extension.dart`, `packages/pydei-editor/src/pydei/editor/demo.py`
- Test: `packages/pydei-editor/tests/test_control.py`

**Interfaces:**
- Produces (em `CodeEditor`; saem `value`, `language`, `read_only`, `get_value`, `set_value`; ficam `dark`, `shortcuts`, `aria_label`, `web_dir`, `monaco_dir`, `on_ready`, `on_shortcut`, `language_for`):
  - `async open_document(uri: str, text: str, language: str, read_only: bool = False) -> None` → post `{"type": "open", "uri", "text", "language", "read_only"}`
  - `async show_document(uri: str) -> None` → `{"type": "show", "uri"}`
  - `async close_document(uri: str) -> None` → `{"type": "close", "uri"}`
  - `async replace_text(uri: str, text: str) -> None` → `{"type": "replace", "uri", "text"}`
  - `async mark_saved(uri: str) -> None` → `{"type": "saved", "uri"}`
  - `async rename_document(old_uri: str, new_uri: str, language: str) -> None` → `{"type": "rename", "old_uri", "new_uri", "language"}`
  - `async get_text(uri: str) -> str` → request `{"op": "get_text", "uri"}`
  - `on_change` com `data` JSON `{"uri": str, "dirty": bool}`, enviado só quando `dirty` muda.

- [ ] **Step 1: Testes** — um teste por método conferindo a mensagem exata (no estilo de `test_set_value_posts_message`), e `test_get_text_requests_with_uri` (resposta `json.dumps("abc")` → `"abc"`). Remover os testes de `get_value`/`set_value`/`language` default.
- [ ] **Step 2: Rodar e ver falhar** — `uv run pytest packages/pydei-editor -q` → FAIL
- [ ] **Step 3: Python** — os métodos acima, com `_post`/`_request`.
- [ ] **Step 4: JavaScript (`index.html`)** — um mapa `docs[uri] = {model, saved, view, readOnly, dirty}`; `open` cria com `monaco.editor.createModel(text, language, monaco.Uri.parse(uri))` e mostra; `show` faz `docs[atual].view = ed.saveViewState()`, `ed.setModel(model)`, `ed.restoreViewState(view)`, `ed.updateOptions({readOnly})`; `close` faz `dispose` e, se era o atual, `ed.setModel(null)`; `replace` faz `model.setValue(text)` e marca salvo; `saved` guarda `model.getAlternativeVersionId()`; `rename` mantém o mesmo *model* (preserva o desfazer), guardando-o sob a chave nova (`docs[new] = docs[old]`, `delete docs[old]`) e troca a linguagem com `setModelLanguage`; o `uri` interno do Monaco fica o antigo, o que só importa para o language server (tarefa 9, registrar em pendências). `get_text` devolve `model.getValue(monaco.editor.EndOfLinePreference.LF)`. Um único `ed.onDidChangeModelContent` calcula `dirty` do *model* atual e posta `{type:"change", uri, dirty}` quando muda. `init` deixa de mandar texto; o editor começa sem *model*. Mensagens para `uri` desconhecido são ignoradas.
- [ ] **Step 5: Dart** — `_config()` perde `read_only` e `language`; o `init` deixa de mandar `text`; o evento `change` repassa os dados da página (`{"uri","dirty"}`) em vez de `{"version"}`.
- [ ] **Step 6: Demo** — abre o arquivo como documento (`open_document(Path(file).as_uri(), text, language_for(file))`); o botão que hoje conta caracteres usa `get_text`; mostra `dirty` no status.
- [ ] **Step 7: Rodar e ver passar** — `uv run pytest packages/pydei-editor -q` → PASS
- [ ] **Step 8: Recompilar e conferir no demo** — `uv run python scripts/build_client.py`; `uv run python -m pydei.editor.demo examples/hello/src/main.py`: editar mostra `dirty: True`, desfazer volta a `False`, o botão mostra o tamanho do texto.
- [ ] **Step 9: Commit** — `git commit -m "feat(editor): one Monaco model per document"`

### Task 4: Área do editor com abas

**Files:**
- Create: `packages/pydei-studio/src/pydei/studio/editor_area.py`
- Modify: `packages/pydei-studio/src/pydei/studio/dialogs.py`, `packages/pydei-studio/src/pydei/studio/strings.py`

**Interfaces:**
- Consumes: Tasks 1–3; `show_message`, `show_error` de `dialogs.py`.
- Produces:
  - `async dialogs.choose(page: ft.Page, title: str, message: str, options: list[str]) -> int | None` (um botão por opção, na ordem; fechar = `None`)
  - `class EditorArea:` `__init__(self, page: ft.Page, root: Path)`; `control: ft.Control`; métodos:
    - `async open(path: Path, preview: bool = True) -> None` (lê com `read_text_file`; `TextFileError`/`OSError` → `show_message`; `_ui.py` com `.pydeiform` ao lado abre `read_only`)
    - `async save(tab: Tab | None = None) -> bool` (aba ativa por padrão; `False` se cancelado ou falhou)
    - `async save_all() -> bool`
    - `async close(tab: Tab) -> bool` (pergunta se alterada; `False` = cancelado)
    - `async check_disk() -> None` (todas as abas; chamado no `FOCUS` e ao ativar)
    - `async renamed(old: Path, new: Path) -> None`; `async deleted(paths: list[Path]) -> None`
    - `dirty_names() -> list[str]`
  - Textos novos (`TEXT`): `save_all`, `dont_save`, `save_changes_title` (`"Unsaved changes"`), `save_changes` (`"Save changes to {name}?"`), `changed_on_disk_title` (`"File changed on disk"`), `changed_on_disk` (`"{name} changed on disk and has unsaved changes here."`), `reload`, `keep_mine`, `overwrite`, `overwrite_prompt` (`"{name} changed on disk since it was opened. Overwrite it?"`), `deleted_suffix` (`" (deleted)"`), `close_studio` (`"Save changes before closing?\n{names}"`), `close_tab` (`"Close"`).

- [ ] **Step 1: `choose` e textos.**
- [ ] **Step 2: `EditorArea`** seguindo a spec ("Área do editor"): barra de abas como `ft.Row(scroll=ft.ScrollMode.AUTO)` de `GestureDetector(on_tap=ativar, on_double_tap=fixar)`; título em itálico na prévia, `●` quando alterada, `×` (`IconButton`) para fechar; `CodeEditor(shortcuts=["ctrl+s", "ctrl+w"], dark=…)`; `on_change` → `tabs.set_dirty` e redesenho; `on_shortcut` → `save()`/`close(active)`; aba de prévia substituída → `close_document`. `uri` = `path.as_uri()`. Recarregar quando a aba não está alterada usa `replace_text` + nova assinatura; alterada → `choose(Reload, Keep mine)`. Arquivo sumido → `tab.deleted = True`. Salvar: `disk_signature != tab.signature` → `choose(Overwrite, Reload, Cancel)`; `OSError` → `show_message`, aba continua alterada.
- [ ] **Step 3: Verificação automática** — `uv run pytest packages/pydei-studio -q` e ruff → PASS
- [ ] **Step 4: Commit** — `git commit -m "feat(studio): tabbed editor area"`

### Task 5: Integração na janela principal

**Files:**
- Modify: `packages/pydei-studio/src/pydei/studio/main_window.py`, `packages/pydei-studio/src/pydei/studio/explorer.py`, `packages/pydei-studio/src/pydei/studio/window.py`

**Interfaces:**
- Consumes: `EditorArea` (Task 4); `Studio` (tarefa 5).
- Produces:
  - `Explorer.__init__(studio, page, on_open_file, on_renamed: Callable[[Path, Path], Awaitable[None]], on_deleted: Callable[[list[Path]], Awaitable[None]])`; chamados depois de `rename_path` e `delete_path` com sucesso.
  - `Studio.editor: EditorArea | None` (para Save All e fechar).
  - `Studio.can_close(page) -> bool`: sem nada alterado → `True`; senão `choose(page, …, close_studio com os nomes das abas e do form, [Save All, Don't Save, Cancel])`; Save All salva form e abas (falha → `False`).

- [ ] **Step 1: Substituir o visualizador** pela `EditorArea`; `open_file` para não-`.pydeiform` chama `editor.open(path)`.
- [ ] **Step 2: Menus e atalhos** — File: New Form, New File, New Folder, Save (aba ativa), Save All (abas + form), Exit; `page.on_keyboard_event`: Ctrl+S → `editor.save()`, Ctrl+W → fechar aba ativa; `FOCUS` da janela → `editor.check_disk()`.
- [ ] **Step 3: Run** — `on_run` chama `studio.save()` e `editor.save_all()`; se `save_all` devolver `False`, não executa.
- [ ] **Step 4: Fechar o Studio** — `request_close` usa `studio.can_close(page)` no lugar de `can_discard`. (`can_discard` continua para trocar de form.)
- [ ] **Step 5: Explorer** — ligar `on_renamed`/`on_deleted`.
- [ ] **Step 6: Verificação automática** — `uv run pytest` e ruff → PASS
- [ ] **Step 7: Verificação manual** — `uv run pydei-studio <cópia do examples/hello>`, item por item do "Pronto quando" da spec; um arquivo CRLF com BOM criado por script (`printf '\xef\xbb\xbfa\r\nb\r\n'`), aberto, fixado e salvo sem editar → bytes idênticos (`cmp`); editado fora (PowerShell `Add-Content`) com a aba limpa → recarrega; com a aba alterada → pergunta.
- [ ] **Step 8: Commit** — `git commit -m "feat(studio): editor tabs in the main window"`

### Task 6: Fechamento

**Files:** `docs/desenvolvimento/requisitos-do-projeto.md` (§23.1, linha "Editor de código"), `docs/desenvolvimento/especificacao-tecnica-do-prototipo.md` (§13), `docs/pendencias.md`, `TAREFAS02.md`

- [ ] **Step 1: Decisões** — §23.1 e §13: um Monaco com um *model* por aba; abas de prévia; BOM e quebra de linha preservados; Save / Don't Save / Cancel.
- [ ] **Step 2: Pendências** — retirar "Alterações não salvas: só descartar?" (resolvida) e "Visualizador mostra o texto antigo…" (resolvida); acrescentar: quebras de linha misturadas viram uma só ao salvar arquivo editado; `uri` interno do Monaco não muda ao renomear (afeta a tarefa 9); o que a verificação manual revelar.
- [ ] **Step 3: `TAREFAS02.md`** — tarefa 6 "Concluída".
- [ ] **Step 4: Verificação completa**

```bash
uv run pytest
uv run --python 3.12 pytest
uv run pytest packages/pydei-core packages/pydei-designer --cov=pydei.core --cov=pydei.designer --cov-branch --cov-fail-under=100
uv run ruff check . && uv run ruff format --check .
NO_MKDOCS_2_WARNING=1 uv run --with mkdocs-material mkdocs build --strict
graphify update .
```
Expected: tudo verde.

- [ ] **Step 5: Commit** — `git commit -m "docs: close task 6 (tabbed editor)"`
