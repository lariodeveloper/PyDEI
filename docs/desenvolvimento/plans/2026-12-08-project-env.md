# Ambiente Python do projeto: plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Objetivo:** cada projeto PyDEI ganha um `.venv` próprio, sincronizado com `uv sync`, com o `pydei-runtime` editável vindo do workspace, e o Run usa esse ambiente.

**Arquitetura:**
- A lógica sem Flet fica num módulo novo, `pydei.designer.environment`, com 100% de cobertura: fonte do runtime no `pyproject.toml`, comando do uv e caminho do interpretador.
- O `pydei.studio.environment` localiza o runtime e roda o uv. O `window.py` liga tudo à interface (indicador, diálogos, Run).

**Stack:** Python 3.12+, `tomllib`, `subprocess`, uv 0.13, Flet 1.1.4, pytest.

**Spec:** `docs/desenvolvimento/specs/2026-12-08-project-env-design.md`

## Restrições globais

- `pydei.designer` não importa `flet` nem `pydei.runtime`. O teste de fronteira já existente garante isso. O `pydei.designer` precisa de 100% de cobertura de linhas e branches.
- Linha gravada no `pyproject.toml`, exatamente: `pydei-runtime = { path = "<caminho>", editable = true }`, sob `[tool.uv.sources]`.
- `<caminho>`: relativo à raiz do projeto quando possível, senão absoluto. Sempre com `/`.
- O `pyproject.toml` do usuário mantém BOM, quebras de linha (LF/CRLF) e todos os bytes fora do trecho inserido ou trocado.
- Comando: `["uv", "sync"]`, mais `["--python", X]` quando `[tool.pydei] python = "X"`.
- Interpretador: `.venv/Scripts/python.exe` no Windows, `.venv/bin/python` nos outros sistemas.
- Textos da interface só em `pydei/studio/strings.py`, em inglês.
- Commits em inglês, sem `Co-Authored-By` nem outra atribuição ao Claude.
- Branch `feature/project-env` a partir do `develop`, com PR para o `develop`. O CI exige `test (3.12)`, `test (3.14)`, `lint` e `docs`.

## Foco da revisão

- **Projeto em outro drive que o workspace** (por exemplo, `D:\apps\x` com o Studio em `E:\PyDEI`): o caminho precisa sair absoluto, sem exceção. Testado na Tarefa 1 (`test_source_path_absolute_on_other_drive`).
- **Caminhos com espaços e acentos** no projeto: a linha TOML precisa continuar válida e apontar para o runtime. Testado na Tarefa 1 (`test_ensure_source_with_spaces_and_accents`).
- **`[tool.pydei] python` com tipo errado** (por exemplo, `python = 3.12` como número): `ProjectError` claro, e não um traceback. Testado na Tarefa 1 (`test_load_project_rejects_non_string_python`).
- **stderr do uv com bytes que não são UTF-8, ou muito longo:** o diálogo mostra só as últimas 20 linhas, decodificadas com `errors="replace"`. Testado na Tarefa 2 (`test_run_sync_failure_reports_stderr_tail`).
- **Fechar o Studio ou clicar em Run durante o sync:** o Run fica desabilitado enquanto o sync roda. Fechar o Studio no meio deixa o `uv` terminar sozinho, o que é inofensivo. Só há verificação manual, na Tarefa 3.

---

### Tarefa 1: Lógica do ambiente no designer

**Arquivos:**
- Criar: `packages/pydei-designer/src/pydei/designer/environment.py`
- Modificar: `packages/pydei-designer/src/pydei/designer/project.py` (`Project`, `load_project`, `create_project`)
- Modificar: `packages/pydei-designer/src/pydei/designer/__init__.py` (exportar os novos nomes)
- Criar: `packages/pydei-designer/tests/test_environment.py`
- Modificar: `packages/pydei-designer/tests/test_project.py` (chamadas de `create_project`)

**Interfaces:**
- Produz:
  - `Project` ganha o campo `python: str | None = None`, o último, com valor padrão;
  - `create_project(path: Path, name: str, runtime_dir: Path) -> Project`;
  - em `pydei.designer.environment`:
    - `RUNTIME_PACKAGE = "pydei-runtime"`;
    - `is_runtime_dir(path: Path) -> bool`: `path/pyproject.toml` existe e tem `project.name == "pydei-runtime"`;
    - `runtime_source_path(root: Path, runtime_dir: Path) -> str`;
    - `class SourceResult(enum.StrEnum)`, com `INSERTED = "inserted"`, `PRESENT = "present"` e `FIXED = "fixed"`;
    - `ensure_runtime_source(root: Path, runtime_dir: Path) -> SourceResult`, que lança `ProjectError`;
    - `sync_command(project: Project) -> list[str]`;
    - `venv_python(root: Path) -> Path`.

  Todos são reexportados em `pydei.designer`.

- [ ] **Passo 1: Branch**

```bash
git checkout develop && git pull
git checkout -b feature/project-env    # equivalente a git flow feature start project-env
git add docs/desenvolvimento/specs/2026-12-08-project-env-design.md docs/desenvolvimento/plans/2026-12-08-project-env.md
git commit -m "docs: add project environment design and plan"
```

- [ ] **Passo 2: Escrever os testes que falham, em `tests/test_environment.py`**

A fixture `runtime(tmp_path)` cria `tmp_path/"ws"/"packages"/"pydei-runtime"/pyproject.toml` com `[project]\nname = "pydei-runtime"\n` e devolve a pasta. `LINE(p)` é `f'pydei-runtime = {{ path = "{p}", editable = true }}'`. Testes:

- `test_is_runtime_dir`: verdadeiro para a fixture; falso para uma pasta sem `pyproject.toml`, para outro `name` e para TOML inválido.
- `test_source_path_relative`: com o projeto em `tmp_path/"ws"/"examples"/"hello"`, o resultado é `"../packages/pydei-runtime"`.
- `test_source_path_absolute_on_other_drive`: com `monkeypatch.setattr(os.path, "relpath", raising ValueError)`, o resultado é `runtime.resolve().as_posix()`.
- `test_ensure_source_appends_table`: num `pyproject.toml` sem `[tool.uv.sources]`, o resultado é `INSERTED`. O arquivo novo é igual ao original + `"\n[tool.uv.sources]\n" + LINE(rel) + "\n"`. Se o original não terminava em `\n`, entra um `\n` a mais antes.
- `test_ensure_source_inserts_into_existing_table`: com `[tool.uv.sources]\nother = { path = "x" }\n`, o resultado é `INSERTED`. A linha entra logo depois do cabeçalho, e `other` continua igual.
- `test_ensure_source_present_is_untouched`: com uma fonte válida, o resultado é `PRESENT`, e os bytes ficam idênticos.
- `test_ensure_source_fixes_stale_path`: com a linha no formato do Studio e `path = "../gone"`, o resultado é `FIXED`. Só o caminho muda, e os bytes do resto ficam idênticos.
- `test_ensure_source_rejects_unknown_shape`: os dois casos abaixo lançam `ProjectError`, e a mensagem contém a linha a acrescentar:
  - `pydei-runtime = { git = "https://x" }`, que não é o runtime;
  - `[tool.uv]\nsources = { other = { path = "x" } }`, uma tabela inline sem cabeçalho.
- `test_ensure_source_preserves_crlf_and_bom`: num arquivo que começa com `b"\xef\xbb\xbf"` e usa `\r\n`, o resultado começa com o BOM. Todas as quebras de linha do arquivo continuam `\r\n`, inclusive as inseridas.
- `test_ensure_source_with_spaces_and_accents`: com o projeto e o workspace sob `tmp_path/"Meus Projetos"/"Ação"`, `tomllib` relê o arquivo, e `root / path` resolve para o runtime.
- `test_sync_command`: sem `python`, dá `["uv", "sync"]`; com `python="3.12"`, dá `["uv", "sync", "--python", "3.12"]`.
- `test_venv_python`: com `monkeypatch` de `sys.platform`, dá `root/".venv"/"Scripts"/"python.exe"` para `"win32"` e `root/".venv"/"bin"/"python"` para `"linux"`.

Em `tests/test_project.py`:
- todas as chamadas `create_project(root, name)` passam a receber `runtime`;
- `test_create_project_adds_runtime_source`: o `pyproject.toml` criado tem a fonte, e `ensure_runtime_source` devolve `PRESENT`;
- `test_load_project_reads_python`: `python = "3.12"` em `[tool.pydei]` dá `project.python == "3.12"`;
- `test_load_project_rejects_non_string_python`: `python = 3.12` lança `ProjectError`.

- [ ] **Passo 3: Ver os testes falharem**

Rode `uv run pytest packages/pydei-designer -q`. O resultado esperado é falha, com `ModuleNotFoundError: pydei.designer.environment` ou `TypeError` de `create_project`.

- [ ] **Passo 4: Implementar**

`ensure_runtime_source`, nesta ordem:
1. Leia os bytes do arquivo. Guarde o BOM (`b"\xef\xbb\xbf"`) e a quebra de linha: `"\r\n"` se aparece no texto, senão `"\n"`. Converta o texto com `tomllib`; um erro vira `ProjectError`.
2. `sources = data.get("tool", {}).get("uv", {}).get("sources")`:
   - **`sources is None`:** acrescente ao final (com uma quebra de linha antes, se faltar) `nl + "[tool.uv.sources]" + nl + line + nl`. O resultado é `INSERTED`.
   - **Tem `pydei-runtime`, é `dict` com `path`, e `is_runtime_dir(root / path)`:** `PRESENT`, sem gravar nada.
   - **Tem `pydei-runtime`, mas não é válido:** a regex `^pydei-runtime\s*=\s*\{\s*path\s*=\s*"([^"]*)"\s*,\s*editable\s*=\s*true\s*\}[ \t]*$` (MULTILINE) precisa achar exatamente uma linha. Troque só o grupo do caminho. O resultado é `FIXED`. Em qualquer outro caso, `ProjectError`.
   - **Não tem a chave:** a regex `^\[tool\.uv\.sources\][ \t]*\r?$` precisa achar exatamente uma linha. Insira `line + nl` depois do fim dela. O resultado é `INSERTED`. Senão, `ProjectError`.
3. Grave com o BOM original e `newline=""`.

A mensagem do `ProjectError` é: `Cannot update pyproject.toml safely; add under [tool.uv.sources]: <line>`.

Os outros pontos:
- `create_project` grava o `pyproject.toml` como hoje e chama `ensure_runtime_source`.
- `load_project` lê `config.get("python")`; se não for `None` nem `str`, lança `ProjectError("[tool.pydei] python must be a string, e.g. \"3.12\"")`.

- [ ] **Passo 5: Verificar**

Rode:

```bash
uv run pytest packages/pydei-core packages/pydei-designer --cov=pydei.core --cov=pydei.designer --cov-branch --cov-fail-under=100
```

O resultado esperado é tudo passando, com cobertura de 100%. Depois rode `uv run ruff check . && uv run ruff format --check .`, que deve sair limpo.

- [ ] **Passo 6: Commit**

```bash
git add packages/pydei-designer
git commit -m "feat(designer): manage the project's runtime source and uv sync command"
```

### Tarefa 2: uv e interpretador no Studio

**Arquivos:**
- Criar: `packages/pydei-studio/src/pydei/studio/environment.py`
- Modificar: `packages/pydei-studio/src/pydei/studio/runner.py`
- Criar: `packages/pydei-studio/tests/test_environment.py`
- Modificar: `packages/pydei-studio/tests/test_runner.py`
- Modificar: `pyproject.toml` da raiz (`[tool.pytest.ini_options] markers = ["slow: runs uv sync for real (network on first run)"]`)

**Interfaces:**
- Consome, da Tarefa 1: `sync_command`, `venv_python`, `create_project`, `Project`.
- Produz, em `pydei.studio.environment`:
  - `find_runtime_dir() -> Path | None`: usa `importlib.util.find_spec("pydei.runtime").origin` e sobe até a primeira pasta-mãe que passa em `is_runtime_dir`. Devolve `None` se não achar;
  - `class UvNotFoundError(Exception)`;
  - `class SyncError(Exception)`, com o atributo `output: str` (as últimas 20 linhas do stderr);
  - `run_sync(project: Project, uv: str = "uv") -> None`: chamada bloqueante. Roda `sync_command(project)` com o primeiro item trocado por `uv`, `cwd=project.root`, `capture_output=True`. Lança `UvNotFoundError` quando ocorre `FileNotFoundError`, e `SyncError` quando o código de saída não é 0;
  - `recreate(project: Project, uv: str = "uv") -> None`: chama `shutil.rmtree(root/".venv", ignore_errors=True)` e depois `run_sync`.
- Produz em `runner.py`: `AppRunner(project_root: Path, python: Path)`. O `start()` roda `[str(python), "src/main.py"]`.

- [ ] **Passo 1: Escrever os testes que falham**

- `test_runner.py`: os testes existentes passam a criar `AppRunner(tmp_path, Path(sys.executable))`. `test_start_uses_given_python`: um `main.py` que grava `sys.executable` num arquivo; o arquivo contém o `python` passado.
- `test_find_runtime_dir`: aponta para `.../packages/pydei-runtime`, e `is_runtime_dir` é verdadeiro.
- `test_run_sync_uv_missing`: `run_sync(project, uv="uv-does-not-exist-xyz")` lança `UvNotFoundError`.
- `test_run_sync_failure_reports_stderr_tail`: num projeto com `pyproject.toml` inválido (`"[project\n"`), lança `SyncError`. `output` não é vazio e tem no máximo 20 linhas. Esse teste é pulado com `pytest.mark.skipif(shutil.which("uv") is None, ...)`.
- `test_sync_creates_working_venv` (`@pytest.mark.slow`, pulado sem uv): roda `create_project(tmp_path/"app", "app", find_runtime_dir())`, depois `run_sync`. Em seguida, `subprocess.run([venv_python(root), "-c", "import pydei.runtime"])` termina com código 0. Depois roda `recreate`, e o mesmo import passa de novo.

- [ ] **Passo 2: Ver os testes falharem**

Rode `uv run pytest packages/pydei-studio -q`. O resultado esperado é falha por import ou por `TypeError` de `AppRunner`.

- [ ] **Passo 3: Implementar**

Implemente as interfaces acima. Decodifique o stderr com `errors="replace"`.

- [ ] **Passo 4: Verificar**

Rode `uv run pytest -q`. O resultado esperado é tudo passando, inclusive o `slow`. Rode também o ruff, que deve sair limpo.

- [ ] **Passo 5: Commit**

```bash
git add pyproject.toml packages/pydei-studio
git commit -m "feat(studio): run uv sync and start the app with the project's interpreter"
```

### Tarefa 3: Ligação com a interface

**Arquivos:**
- Modificar: `packages/pydei-studio/src/pydei/studio/window.py`
- Modificar: `packages/pydei-studio/src/pydei/studio/dialogs.py`: `ask(page, title, message, yes: str = TEXT["yes"], no: str = TEXT["no"])`
- Modificar: `packages/pydei-studio/src/pydei/studio/strings.py`

**Interfaces:**
- Consome: `find_runtime_dir`, `run_sync`, `recreate`, `UvNotFoundError`, `SyncError` (Tarefa 2); `ensure_runtime_source`, `SourceResult`, `venv_python`, `create_project(path, name, runtime_dir)` (Tarefa 1).

Textos novos em `strings.py`:

| Chave | Texto |
|---|---|
| `preparing_env` | `"Preparing Python environment…"` |
| `env_error_title` | `"Python environment"` |
| `uv_not_found` | `"uv was not found. Install it from https://docs.astral.sh/uv/ and reopen the project."` |
| `runtime_not_found` | `"PyDEI Studio must run from the PyDEI source workspace to set up projects (pydei-runtime is not on PyPI yet)."` |
| `sync_failed` | `"uv sync failed:\n\n{output}"` |
| `recreate` | `"Recreate"` |
| `close` | `"Close"` |
| `source_fixed` | `"Updated the pydei-runtime path in pyproject.toml"` |

- [ ] **Passo 1: Implementar o fluxo no `studio_main`**

1. **Runtime:** `runtime_dir = find_runtime_dir()`. Se der `None`, mostre `show_error(env_error_title, runtime_not_found)` e siga com o ambiente desabilitado. Se o projeto precisar ser criado sem runtime, mostre o erro e feche a janela.
2. **Fonte do runtime:** `create_project(project_path, name, runtime_dir)`. Para um projeto existente, chame `ensure_runtime_source(project.root, runtime_dir)`. Se o resultado for `FIXED`, mostre `show_message(source_fixed)`. Se der `ProjectError`, mostre `show_error` e deixe o ambiente desabilitado.
3. **`async def prepare_env() -> bool`:**
   - mostra o indicador (`ft.ProgressRing(width=16, height=16)` + `ft.Text(TEXT["preparing_env"])`, num `ft.Row` à direita dos botões) e desabilita o Run;
   - roda `await asyncio.to_thread(run_sync, project)`;
   - em caso de `UvNotFoundError`, mostra `show_error(uv_not_found)`;
   - em caso de `SyncError`, pergunta `ask(..., sync_failed.format(output=...), yes=TEXT["recreate"], no=TEXT["close"])`. Se a resposta for Recreate, roda `await asyncio.to_thread(recreate, project)` e trata o resultado do mesmo jeito;
   - no fim, esconde o indicador. Devolve `True` só com o ambiente pronto, e o Run fica habilitado só nesse caso.
4. **Ao abrir:** depois de `open_form(project.main_form)`, chama `await prepare_env()`. Assim, o formulário aparece antes do sync terminar.
5. **`on_run`** vira `async`: `save()`; `if await prepare_env(): runner.start()` e mostra `app_running`.
6. **Runner:** `runner = AppRunner(project.root, venv_python(project.root))`.

- [ ] **Passo 2: Verificar a suíte e o lint**

Rode `uv run pytest -q` e `uv run ruff check . && uv run ruff format --check .`. O resultado esperado é tudo passando e limpo.

- [ ] **Passo 3: Verificação manual**

1. `uv run pydei-studio <scratchpad>/novo`, respondendo Yes: o indicador aparece e some, e o `.venv` existe. Run abre o app.
2. Com o uv renomeado no PATH (por exemplo, `PATH` sem a pasta do uv, numa sessão separada): aparece o diálogo `uv_not_found`, e o Run fica desabilitado.
3. Corrompa o `pyproject.toml` do projeto e reabra: aparece o diálogo com o stderr. Close deixa o Run desabilitado.

Se não for possível abrir a interface, peça ao dono para rodar estes passos.

- [ ] **Passo 4: Commit**

```bash
git add packages/pydei-studio
git commit -m "feat(studio): prepare the project environment on open and before Run"
```

### Tarefa 4: Exemplo, documentação e PR

**Arquivos:**
- Modificar: `examples/hello/pyproject.toml` (via `ensure_runtime_source`, e não à mão)
- Modificar: `examples/hello/.gitignore` (acrescentar `uv.lock`)
- Modificar: `docs/pendencias.md`, `docs/desenvolvimento/requisitos-do-projeto.md` §23.1, `docs/desenvolvimento/especificacao-tecnica-do-prototipo.md` §13 e a linha 52 (§2.2), `TAREFAS02.md`

- [ ] **Passo 1: Atualizar o exemplo**

```bash
uv run python -c "from pathlib import Path; from pydei.designer import ensure_runtime_source; print(ensure_runtime_source(Path('examples/hello'), Path('packages/pydei-runtime')))"
```

O resultado esperado é `inserted`, e o `git diff examples/hello/pyproject.toml` mostra só o bloco com `path = "../../packages/pydei-runtime"`.

- [ ] **Passo 2: `uv run` dentro do exemplo**

Rode `cd examples/hello && uv run python -c "import pydei.runtime"`. O resultado esperado é código de saída 0. Depois rode `uv run python src/main.py`: a janela do app abre. Feche a janela, ou encerre o processo depois de confirmar. Por fim, `git status --short examples/hello` não mostra `uv.lock` nem `.venv`.

- [ ] **Passo 3: Documentação**

- **`pendencias.md`:**
  - retirar a linha "`uv run` não funciona dentro de um projeto gerado";
  - acrescentar, em `## Versão 0.2`, a seção `### Ambiente do projeto` com estas linhas:
    - "Projeto preso ao caminho do workspace": a fonte é editável e local até a publicação no PyPI. Quando: 0.5;
    - "Studio instalado fora do workspace não prepara ambientes": `runtime_not_found`. Quando: 0.5.
- **Requisitos §23.1:** uma linha com a decisão, apontando para a spec `2026-12-08-project-env-design.md`: ambiente por projeto com `uv sync` ao abrir e antes do Run, runtime editável do workspace até a 0.5, e `[tool.pydei] python`.
- **Spec 0.1:**
  - na linha 52, marcar como resolvido na 0.2, com referência à spec nova;
  - no §13, acrescentar a mesma decisão.
- **`TAREFAS02.md`:** a tarefa 2 passa para `Concluída`.

- [ ] **Passo 4: Commit, push, PR e CI**

```bash
git add examples/hello/pyproject.toml examples/hello/.gitignore docs TAREFAS02.md
git commit -m "docs: close task 2 (project environment)"
git push -u origin feature/project-env
gh pr create --base develop --title "feat: per-project Python environment with uv" --body "Implements task 2 of TAREFAS02.md (spec: docs/desenvolvimento/specs/2026-12-08-project-env-design.md)."
```

Depois espere os checks terminarem. O resultado esperado são os quatro checks como `pass`, inclusive o teste `slow` no Windows.
