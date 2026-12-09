# Explorador de arquivos e Studio em duas janelas: plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Studio em duas janelas (principal com menu, barra de atividades, Explorer, visualizador e console; designer com paleta, árvore, área de design e Inspector), com um Explorer que lista, abre, cria, renomeia e apaga arquivos do projeto.

**Architecture:** a lógica de arquivos (listar, ocultar pelo `.gitignore`, classificar, validar nomes, criar, renomear, apagar) fica em `pydei.designer.files`, sem Flet e com 100% de cobertura. O `StudioState` ganha as operações que afetam o form aberto. As duas janelas são dois `ft.run_async` no mesmo loop, compartilhando um objeto `Studio` (estado, runner, console).

**Tech Stack:** Python 3.12/3.14, Flet 1.1.4, Monaco (extensão `pydei-editor`), `send2trash`, pytest, ruff.

**Spec:** `docs/desenvolvimento/specs/2026-12-09-project-explorer-design.md`

## Global Constraints

- `pydei.core` e `pydei.designer` nunca importam `flet`; ambos com 100% de cobertura de linhas e ramos.
- Textos de interface em inglês, só em `pydei/studio/strings.py`. Mensagens de erro do designer seguem o padrão atual (texto em inglês na exceção, como `ProjectError`).
- Dependências com licença permissiva e Python puro: `send2trash` (BSD-3-Clause), versão fixada com `==` como o `parso`.
- Nunca criar `src/pydei/__init__.py`.
- Commits em inglês, sem `Co-Authored-By` nem outra atribuição ao Claude. Nunca `--no-verify`.
- Sempre ocultos: `.venv`, `__pycache__`, `.git`. Só o `.gitignore` da raiz é lido.
- Arquivo de texto exibido só se for UTF-8 e tiver até 1 MB (1 048 576 bytes).
- Protegidos: `pyproject.toml`, `src/main.py`, os três arquivos do form principal e toda pasta que contenha um deles.

## Review Focus

1. **Renomear só mudando maiúsculas** (`a.py` → `A.py`) no Windows, onde o sistema de arquivos não diferencia: deve renomear, não recusar por "já existe". Teste na Tarefa 3.
2. **Pasta sem permissão de leitura** dentro do projeto: a listagem pula a pasta e não quebra o Explorer. Teste na Tarefa 2.
3. **`.gitignore` com BOM, CRLF ou bytes que não são UTF-8**: as regras valem do mesmo jeito, e o que não for decodificável não derruba a listagem. Teste na Tarefa 1.
4. **Arquivo apagado ou renomeado fora do Studio** depois de a árvore ser montada: renomear ou apagar dá `FileOpError` com mensagem, não um traceback. Teste na Tarefa 3.
5. **Pasta ligada por *junction* ou link simbólico** (ciclo): a listagem não segue links de pasta e não entra em recursão infinita. Teste na Tarefa 2, pulado se o sistema não permitir criar o link.

---

### Task 1: Regras de ocultação (`.gitignore`)

**Files:**
- Create: `packages/pydei-designer/src/pydei/designer/files.py`
- Test: `packages/pydei-designer/tests/test_files.py`

**Interfaces:**
- Produces:
  - `ALWAYS_HIDDEN: frozenset[str] = frozenset({".venv", "__pycache__", ".git"})`
  - `class IgnoreRules:` `__init__(self, lines: list[str])`; `ignored(self, rel: str, is_dir: bool) -> bool` (`rel` em POSIX, relativo à raiz, sem `/` no começo).
  - `load_ignore(root: Path) -> IgnoreRules`: lê `root/.gitignore` (ausente → sem regras).

- [ ] **Step 1: Escrever os testes**

```python
@pytest.mark.parametrize("lines, rel, is_dir, expected", [
    (["*.log"], "a.log", False, True),
    (["*.log"], "src/b.log", False, True),
    (["/build"], "build", True, True),
    (["/build"], "src/build", True, False),
    (["dist/"], "dist", True, True),
    (["dist/"], "dist", False, False),
    (["docs/*.md"], "docs/a.md", False, True),
    (["docs/*.md"], "x/docs/a.md", False, False),
    (["**/tmp"], "a/b/tmp", True, True),
    (["a/**/z"], "a/z", False, True),
    (["a/**/z"], "a/b/c/z", False, True),
    (["file?.txt"], "file1.txt", False, True),
    (["file?.txt"], "file10.txt", False, False),
    (["*.log", "!keep.log"], "keep.log", False, False),
    (["# *.py", "", "   "], "a.py", False, False),
    (["logs/**"], "logs/x/y.txt", False, True),
])
def test_ignore_rules(lines, rel, is_dir, expected): ...

def test_load_ignore_missing_file(tmp_path):  # ignored("x", False) is False

def test_load_ignore_bom_crlf_and_bad_bytes(tmp_path):  # Review focus 3
    # bytes b"\xef\xbb\xbf*.log\r\nbad\xff\r\n/out\r\n"
    # ignored("a.log") and ignored("out", True) are True; no exception
```

- [ ] **Step 2: Rodar e ver falhar**

Run: `uv run pytest packages/pydei-designer/tests/test_files.py -v`
Expected: FAIL (`ModuleNotFoundError: pydei.designer.files`)

- [ ] **Step 3: Implementar `IgnoreRules` e `load_ignore`**

`load_ignore` lê com `encoding="utf-8-sig", errors="replace"` e `splitlines()`. Cada linha vira uma regra `(regex, negate, dir_only)`:
- `strip()`; vazia ou começando com `#` é ignorada; `!` no começo → `negate`; `/` no fim → `dir_only` (tira a barra);
- `anchored = "/" in padrão` (depois de tirar a barra do fim); depois tira o `/` do começo;
- tradução: `**/` → `(?:.*/)?`, `/**` no fim → `/.*`, `**` → `.*`, `*` → `[^/]*`, `?` → `[^/]`, o resto `re.escape`;
- prefixo `(?:.*/)?` quando não ancorado; comparação com `re.fullmatch`.

`ignored` percorre as regras em ordem: a última que casar decide (`not negate`); regras `dir_only` só valem para pastas.

- [ ] **Step 4: Rodar e ver passar**

Run: `uv run pytest packages/pydei-designer/tests/test_files.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add packages/pydei-designer
git commit -m "feat(designer): gitignore subset for the project explorer"
```

### Task 2: Árvore do projeto e classificação

**Files:**
- Modify: `packages/pydei-designer/src/pydei/designer/files.py`, `packages/pydei-designer/src/pydei/designer/__init__.py`
- Test: `packages/pydei-designer/tests/test_files.py`

**Interfaces:**
- Consumes: `IgnoreRules`, `load_ignore`, `ALWAYS_HIDDEN` (Task 1); `Project` (`root`, `main_form`).
- Produces:
  - `@dataclass(frozen=True) class Entry: path: Path; is_dir: bool; generated: bool = False; children: tuple[Entry, ...] = ()`
  - `list_tree(root: Path) -> list[Entry]`: itens da raiz, recursivo, filtrado, pastas primeiro e depois arquivos, cada grupo por `name.casefold()`.
  - `form_files(path: Path) -> list[Path]`: se `path` é `x.pydeiform`, `x.py` ou `x_ui.py` e `x.pydeiform` existe na mesma pasta, devolve os membros que existem em ordem `[.pydeiform, .py, _ui.py]`; senão `[]`.
  - `is_protected(project: Project, path: Path) -> bool`
  - Exportar `Entry`, `FileOpError` (Task 3), `list_tree`, `form_files`, `is_protected` e as funções da Task 3 em `pydei.designer`.

- [ ] **Step 1: Escrever os testes** (projeto montado com `create_project(tmp_path / "p", "app", runtime)`, a fixture `runtime` do `conftest.py`)

```python
def test_list_tree_hides_always_hidden_and_gitignored(project):
    # create .venv/, src/__pycache__/, .git/, uv.lock; root .gitignore has "uv.lock"
    # names at root exclude .venv, .git, uv.lock; src children exclude __pycache__

def test_list_tree_sorts_folders_first_case_insensitive(tmp_path):
    # files "b.py", "A.py", folders "z", "M" -> ["M", "z", "A.py", "b.py"]

def test_list_tree_marks_generated_ui_module(project):
    # main_window_ui.py.generated is True; main_window.py.generated is False

def test_ui_module_without_form_is_not_generated(tmp_path):  # lonely x_ui.py -> False

def test_list_tree_skips_unreadable_folder(tmp_path, monkeypatch):  # Review focus 2
    # Path.iterdir raises PermissionError for one folder -> that folder listed with no children

def test_list_tree_does_not_follow_dir_links(tmp_path):  # Review focus 5
    # os.symlink(tmp_path, tmp_path / "loop", target_is_directory=True); skip on OSError
    # "loop" appears with no children

def test_form_files(project):
    # from each of the three -> all three; "src/main.py" -> []; x_ui.py alone -> []

def test_is_protected(project):
    # pyproject.toml, src/main.py, the three main form files, src, src/forms -> True
    # README.md and a second form's files -> False
```

- [ ] **Step 2: Rodar e ver falhar**

Run: `uv run pytest packages/pydei-designer/tests/test_files.py -v`
Expected: FAIL (`ImportError`)

- [ ] **Step 3: Implementar**

`list_tree` usa `os.scandir` (ou `iterdir`) por pasta, com o caminho relativo em POSIX para `IgnoreRules`; não desce em pasta que é link (`is_symlink()` ou *junction*: `Path.is_junction()` no 3.12+); `PermissionError`/`OSError` ao ler a pasta → filhos vazios. `is_protected(project, path)`: o conjunto fixo é `{root/"pyproject.toml", root/"src"/"main.py", *form_files(project.main_form)}`; `path` é protegido se está no conjunto ou se algum item do conjunto está dentro dele (`item.is_relative_to(path)`).

- [ ] **Step 4: Rodar e ver passar**

Run: `uv run pytest packages/pydei-designer/tests/test_files.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add packages/pydei-designer
git commit -m "feat(designer): list the project tree for the explorer"
```

### Task 3: Criar, renomear e apagar

**Files:**
- Modify: `packages/pydei-designer/src/pydei/designer/files.py`, `packages/pydei-designer/pyproject.toml`
- Test: `packages/pydei-designer/tests/test_files.py`

**Interfaces:**
- Consumes: `form_files`, `is_protected` (Task 2).
- Produces:
  - `class FileOpError(Exception)`
  - `check_name(folder: Path, name: str, current: Path | None = None) -> None`: levanta `FileOpError`. `current` é o item sendo renomeado (permite mudar só maiúsculas).
  - `create_file(folder: Path, name: str) -> Path` (vazio) e `create_folder(folder: Path, name: str) -> Path`
  - `rename(project: Project, path: Path, new_name: str) -> Path`
  - `delete_targets(project: Project, path: Path) -> list[Path]`: o que será apagado (o conjunto do form ou `[path]`); levanta se protegido.
  - `count_files(folder: Path) -> int` (arquivos dentro da pasta, recursivo, para a confirmação)
  - `delete(project: Project, path: Path, trash: Callable[[str], None] = send2trash) -> list[Path]`
- Mensagens exatas (`FileOpError`):
  - `"Enter a name"`, `"Names cannot contain / or \\"`, `"Names cannot contain < > : \" | ? *"`, `"{name} is a reserved name on Windows"`, `"Names cannot end with a space or a dot"`, `"{name} already exists"`, `"Use File → New Form to create forms"`, `"Renaming forms comes in 0.4"`, `"{name} is needed to run the project and cannot be renamed or deleted"`, `"{name} no longer exists"`.

- [ ] **Step 1: Adicionar a dependência**

Run: `uv add --package pydei-designer "send2trash==<última versão>"` e confirmar a licença BSD-3-Clause no PyPI.

- [ ] **Step 2: Escrever os testes**

```python
@pytest.mark.parametrize("name", ["", "  ", "a/b", "a\\b", "a:b", "a?", "CON", "nul.txt", "a.", "a "])
def test_check_name_rejects(tmp_path, name): ...

def test_check_name_rejects_existing_case_insensitive(tmp_path):  # "A.py" when "a.py" exists

def test_check_name_allows_case_only_rename(tmp_path):  # Review focus 1: current=a.py, name "A.py"

def test_create_file_and_folder(tmp_path):  # file empty; folder is dir

def test_create_file_rejects_pydeiform(tmp_path):  # "x.pydeiform" -> "Use File → New Form..."

def test_rename_file_and_case_only(project):  # README.md -> notes.md; a.py -> A.py (name on disk is "A.py")

def test_rename_refuses_form_members(project):  # second form's .py -> "Renaming forms comes in 0.4"

def test_rename_refuses_protected(project):  # src/main.py, src

def test_delete_targets_form_trio(project):  # second form's _ui.py -> three paths

def test_delete_uses_trash_and_returns_paths(project):  # fake trash records str paths; files reported

def test_delete_refuses_protected(project): ...

def test_count_files(tmp_path):  # nested folder with 3 files -> 3

def test_missing_path_raises(project):  # Review focus 4: rename/delete of a removed path -> "... no longer exists"
```

- [ ] **Step 3: Rodar e ver falhar**

Run: `uv run pytest packages/pydei-designer/tests/test_files.py -v`
Expected: FAIL

- [ ] **Step 4: Implementar**

Nomes reservados: `CON PRN AUX NUL COM1–COM9 LPT1–LPT9`, comparando o nome antes do primeiro ponto, sem diferenciar maiúsculas. "Já existe": algum item da pasta com `name.casefold()` igual, exceto `current`. Renomear só maiúsculas no Windows funciona com `Path.rename` direto.

- [ ] **Step 5: Rodar e ver passar, com cobertura**

Run: `uv run pytest packages/pydei-core packages/pydei-designer --cov=pydei.core --cov=pydei.designer --cov-branch --cov-fail-under=100`
Expected: PASS, 100%

- [ ] **Step 6: Commit**

```bash
git add packages/pydei-designer uv.lock
git commit -m "feat(designer): create, rename and delete project files"
```

### Task 4: `StudioState` e o form aberto

**Files:**
- Modify: `packages/pydei-studio/src/pydei/studio/state.py`
- Test: `packages/pydei-studio/tests/test_state.py`

**Interfaces:**
- Consumes: `rename`, `delete`, `FileOpError` (Task 3).
- Produces:
  - `StudioState.close_form() -> None`: `form_path`, `doc` e `selected_id` viram `None`, `dirty = False`, notifica.
  - `StudioState.rename_path(path: Path, new_name: str) -> Path`: se o form aberto está dentro de `path` (pasta) e `dirty`, levanta `FileOpError("Save the form first")`; senão renomeia e, se o form aberto estava dentro, troca `form_path` pelo novo caminho e notifica.
  - `StudioState.delete_path(path: Path, trash: Callable[[str], None] | None = None) -> list[Path]`: apaga com `delete(project, path)` (ou com o `trash` dado, nos testes); se `form_path` está entre os apagados ou dentro de uma pasta apagada, `close_form()`.

- [ ] **Step 1: Escrever os testes**

```python
def test_close_form(state): ...  # doc None, not dirty, listener called
def test_rename_folder_moves_open_form(state): ...  # form in a non-protected folder; form_path follows
def test_rename_folder_with_unsaved_form_refuses(state): ...  # "Save the form first"; nothing renamed
def test_delete_open_form_closes_it(state): ...  # second form open, deleted with fake trash -> doc None
def test_delete_other_file_keeps_form(state): ...
```

(O form principal é protegido: os testes criam um segundo form com `state.new_form("other")` em `src/forms` e, para a pasta, em `create_form(root / "src" / "extra", "other")`.)

- [ ] **Step 2: Rodar e ver falhar** — `uv run pytest packages/pydei-studio/tests/test_state.py -v` → FAIL
- [ ] **Step 3: Implementar os três métodos**
- [ ] **Step 4: Rodar e ver passar** — mesmo comando → PASS
- [ ] **Step 5: Commit**

```bash
git add packages/pydei-studio
git commit -m "feat(studio): keep the open form in step with file operations"
```

### Task 5: Linguagem no `CodeEditor`

**Files:**
- Modify: `packages/pydei-editor/src/pydei/editor/control.py`, `packages/pydei-editor/src/pydei/editor/__init__.py`, `packages/pydei-editor/flutter/pydei_editor/lib/src/extension.dart` (`_config`), `packages/pydei-editor/src/pydei/editor/web/index.html` (`configure`)
- Test: `packages/pydei-editor/tests/test_control.py`

**Interfaces:**
- Produces:
  - `CodeEditor.language: str = "python"` (vai no `_config` do Dart como `"language"`; no JS, `monaco.editor.setModelLanguage(ed.getModel(), m.language || 'python')`).
  - `language_for(name: str) -> str` em `pydei.editor.control`, exportada em `pydei.editor`: `.py`/`.pyw` → `python`, `.toml` → `ini`, `.json`/`.pydeiform` → `json`, `.md` → `markdown`, `.yaml`/`.yml` → `yaml`, `.html` → `html`, `.css` → `css`, `.js` → `javascript`, `.txt` e o resto → `plaintext`. Sem diferenciar maiúsculas. (O Monaco não tem TOML; `ini` é o mais próximo.)

- [ ] **Step 1: Testes** — `test_language_default_is_python`; `test_language_for` parametrizado com os pares acima, incluindo `"README.MD"` → `markdown` e `"Makefile"` → `plaintext`.
- [ ] **Step 2: Rodar e ver falhar** — `uv run pytest packages/pydei-editor/tests/test_control.py -v` → FAIL
- [ ] **Step 3: Implementar** (Python, Dart e JS)
- [ ] **Step 4: Rodar e ver passar** — mesmo comando → PASS
- [ ] **Step 5: Recompilar o cliente e conferir** — `uv run python scripts/build_client.py`; depois `uv run python -m pydei.editor.demo examples/hello/pyproject.toml` mostra o TOML colorido como `ini`.
- [ ] **Step 6: Commit**

```bash
git add packages/pydei-editor
git commit -m "feat(editor): choose the Monaco language per file"
```

### Task 6: Duas janelas

**Files:**
- Create: `packages/pydei-studio/src/pydei/studio/designer_window.py`, `packages/pydei-studio/src/pydei/studio/main_window.py`
- Modify: `packages/pydei-studio/src/pydei/studio/window.py`, `packages/pydei-studio/src/pydei/studio/__main__.py`, `packages/pydei-studio/src/pydei/studio/strings.py`

**Interfaces:**
- Consumes: `StudioState`, `AppRunner`, `BottomPanel`, `build_palette/tree/design_area/inspector`, diálogos de `dialogs.py`.
- Produces (em `window.py`):
  - `class Studio`: atributos `project_path: Path`, `state: StudioState | None`, `runner`, `bottom: BottomPanel`, `main_page: ft.Page | None`, `designer_page: ft.Page | None`, `ready: asyncio.Event`, `failed: bool`. Métodos:
    - `async can_discard(page: ft.Page) -> bool`
    - `async open_form(page: ft.Page, path: Path) -> None` (o `open_form` de hoje + `show_designer()`)
    - `async show_designer() -> None`: `visible = True`, `to_front()`
    - `async close() -> None`: o encerramento de hoje (mata o sync, `runner.stop()`) e `destroy()` das duas janelas.
  - `async run_studio(project_path: Path) -> None`: `asyncio.gather(ft.run_async(main_window.main), ft.run_async(designer_window.main))`, cada `main` recebendo o mesmo `Studio`.
  - `__main__.main()` chama `asyncio.run(run_studio(path))`.
  - `designer_window.main(page, studio)`: espera `studio.ready`; se `studio.failed`, fecha; senão monta o layout atual (sem barra de ferramentas), título `PyDEI Designer — <form>[ *]`, Ctrl+S e Delete, `prevent_close` e no `CLOSE` só `visible = False`. Sem form, a área mostra `TEXT["no_form"]`.
  - `main_window.main(page, studio)`: o início de `studio_main` de hoje (projeto, ambiente), depois `studio.ready.set()`; `MenuBar` com File (New Form, New File, New Folder, Save, Exit), Run (Run, Stop, Restart), View (Explorer, Designer, Console), Help (About); barra de ferramentas Run/Stop/Restart e indicações; barra de atividades (coluna de 48 px com o `IconButton` do Explorer); área central com um marcador (o visualizador vem na Task 7); console. Ctrl+S salva. Título `PyDEI Studio — <projeto>`. `CLOSE` → `can_discard` → `studio.close()`.
  - Textos novos em `TEXT`: `designer_title`, `menu_file`, `menu_run`, `menu_view`, `menu_help`, `new_file`, `new_folder`, `exit`, `explorer`, `designer`, `about`, `about_text`, `no_form` (`"Open a form from the Explorer"`), `no_file` (`"Open a file from the Explorer"`), `read_only`, `cannot_display` (`"Cannot display this file"`), `generated`, `refresh`, `rename`, `delete`, `new_name`, `delete_title`, `delete_files` (`"Move to the Recycle Bin?\n{files}"`), `delete_folder` (`"Move {name} and its {count} files to the Recycle Bin?"`). Sai `open_form`.

- [ ] **Step 1: Separar o código atual de `window.py` nos três módulos**, sem mudar comportamento além do descrito acima.
- [ ] **Step 2: Verificação automática** — `uv run pytest packages/pydei-studio -v` e `uv run ruff check . && uv run ruff format --check .` → PASS
- [ ] **Step 3: Verificação manual** — `uv run pydei-studio examples/hello`:
  - abrem duas janelas; o designer mostra o `main_window`;
  - Run/Stop/Restart e console funcionam;
  - fechar o designer o esconde, e View → Designer o traz de volta;
  - alterar o form e fechar a principal pergunta sobre descartar; Sim fecha as duas, e o processo termina.
- [ ] **Step 4: Commit**

```bash
git add packages/pydei-studio
git commit -m "feat(studio): split the Studio into main and designer windows"
```

### Task 7: Painel Explorer e visualizador

**Files:**
- Create: `packages/pydei-studio/src/pydei/studio/explorer.py`
- Modify: `packages/pydei-studio/src/pydei/studio/main_window.py`, `packages/pydei-studio/src/pydei/studio/strings.py`

**Interfaces:**
- Consumes: `list_tree`, `Entry`, `create_file`, `create_folder`, `delete_targets`, `count_files`, `FileOpError` (Tasks 2–3); `StudioState.rename_path/delete_path` (Task 4); `CodeEditor`, `language_for` (Task 5); `Studio` (Task 6).
- Produces:
  - `class Explorer`: `__init__(self, studio: Studio, on_open_file: Callable[[Path], Awaitable[None]])`; atributo `control: ft.Control`; `refresh() -> None`; `expanded: set[Path]` (começa com `root/src` e `root/src/forms`); `selected: Path | None`.
  - Em `main_window`: `async open_file(path: Path)`: `.pydeiform` → `studio.open_form(page, path)` (com `can_discard`); outro → lê os bytes; acima de 1 048 576, `UnicodeDecodeError` ou `OSError` → `TEXT["cannot_display"]`; senão `CodeEditor(read_only=True, language=language_for(path.name))` recebe o texto (sem BOM) e o cabeçalho mostra o caminho relativo e `TEXT["read_only"]`.

- [ ] **Step 1: Implementar `explorer.py`** — uma linha por `Entry` com recuo de 16 px por nível (como `tree.py`), ícone de pasta/arquivo, `_ui.py` gerado em cinza com `TEXT["generated"]`; clique seleciona e abre/fecha pasta; `GestureDetector.on_double_tap` e Enter abrem; `on_secondary_tap` e o botão "⋯" abrem o menu (Rename, Delete e, em pasta, New File e New Folder); cabeçalho com o nome do projeto e os botões New File, New Folder, Refresh. Nomes pedidos com `ask_text`; `FileOpError` → `show_message`. Apagar mostra `delete_files` (lista de `delete_targets`) ou `delete_folder` (com `count_files`) antes de `state.delete_path`. Novo arquivo fica selecionado e a pasta dele aberta.
- [ ] **Step 2: Ligar ao `main_window`** — painel entre a barra de atividades e a área central (largura 260), o ícone do Explorer e View → Explorer mostram/escondem; File → New File/New Folder usam a seleção do Explorer; `refresh()` depois de New Form, Save e das operações.
- [ ] **Step 3: Verificação automática** — `uv run pytest` e ruff → PASS
- [ ] **Step 4: Verificação manual** — `uv run pydei-studio examples/hello`: os itens do "Pronto quando" da spec, um por um (sem `.venv`, `__pycache__` e `uv.lock`; `_ui.py` marcado; `.pydeiform` no designer e janela na frente; `main.py`, `pyproject.toml` e `README.md` com a linguagem certa; criar, renomear, apagar; apagar form leva os três; protegidos recusam; uma imagem em `src/assets` mostra "Cannot display this file"). Desfazer as mudanças no `examples/hello` com `git checkout examples/hello` e `git clean -fd examples/hello` depois de conferir o que será limpo.
- [ ] **Step 5: Commit**

```bash
git add packages/pydei-studio
git commit -m "feat(studio): project explorer and read-only file viewer"
```

### Task 8: Fechamento

**Files:**
- Modify: `docs/desenvolvimento/requisitos-do-projeto.md` (§23.1), `docs/desenvolvimento/especificacao-tecnica-do-prototipo.md` (§8.2 com nota da 0.2 e §13), `docs/pendencias.md`, `TAREFAS02.md`, `graphify-out/`

- [ ] **Step 1: Registrar a decisão** — §23.1: Studio em duas janelas no mesmo processo (vários `ft.run_async`), com o motivo. Especificação: nota no §8.2 apontando a spec desta tarefa, e linha no §13.
- [ ] **Step 2: Pendências** — o que ficou para depois: lembrar posição das janelas, vigiar o disco, `.gitignore` de subpastas, arrastar para mover, menu Edit, e o que a verificação manual revelar (foco entre janelas, memória dos dois clientes).
- [ ] **Step 3: `TAREFAS02.md`** — tarefa 5 "Concluída".
- [ ] **Step 4: Verificação completa**

Run:
```bash
uv run pytest
uv run --python 3.12 pytest
uv run pytest packages/pydei-core packages/pydei-designer --cov=pydei.core --cov=pydei.designer --cov-branch --cov-fail-under=100
uv run ruff check . && uv run ruff format --check .
uv run --with mkdocs-material mkdocs build --strict
graphify update .
```
Expected: tudo verde.

- [ ] **Step 5: Commit**

```bash
git add docs TAREFAS02.md graphify-out
git commit -m "docs: close task 5 (project explorer, two-window Studio)"
```
