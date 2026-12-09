# Cliente do Studio com extensões próprias — plano

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** pacote `pydei-editor` com o editor Monaco como extensão Flet, um script que baixa o Monaco e compila o cliente, o Studio abrindo nesse cliente, uma tela de teste e o guia `docs/operacao/monaco.md`.

**Architecture:**
- **Lógica sem Flet** em `pydei.editor.client`, com testes: versão fixada, integridade, impressão dos arquivos e localização do cliente.
- **Controle `CodeEditor`** em `pydei.editor.control`, sobre a extensão Dart `flutter/pydei_editor` (`webview_flutter_windows` 1.3.2), que carrega `web/index.html` com o Monaco servido por host virtual.
- **`scripts/build_client.py`** compila o projeto `packages/pydei-editor/client/` com `flet build windows` e copia o resultado para `build/studio-client/`, com o executável renomeado para `flet.exe`.
- **O `__main__` do Studio** aponta o `FLET_VIEW_PATH` para essa pasta.

**Tech Stack:** Python 3.12+/3.14, Flet 1.1.4, `flet-cli` 1.1.4, Flutter 3.47.9 (via `flet build`), `webview_flutter_windows` 1.3.2, Monaco 0.58.0, hatchling, pytest.

**Spec:** `docs/desenvolvimento/specs/2026-12-08-studio-client-design.md` (o protótipo de referência está em `spikes/editor-monaco/`, fora do git, e os resultados estão em `docs/desenvolvimento/specs/2026-12-08-editor-validation-design.md`).

## Global Constraints

- Flet `==1.1.4` em todo lugar; Windows.
- `pydei.core` e `pydei.designer` não importam `flet` nem `pydei.editor`.
- Monaco fixado: versão `0.58.0`, integrity `sha512-Lj5hlfT4zdM5GSG9VxTHslWnwibGBvO6d9Mq/+9zmb1CkTZnib4+uAZUKl1zg+tMHRgY2OGax6hHKZNBtldR1g==`, tarball `https://registry.npmjs.org/monaco-editor/-/monaco-editor-0.58.0.tgz`.
- Nada do Monaco nem do cliente compilado entra no git: `packages/pydei-editor/src/pydei/editor/monaco/` e `build/` são ignorados.
- Num clone sem cliente e sem Monaco, `uv sync --locked`, `uv run pytest`, o ruff e o CI passam.
- Licença do `pydei-editor`: MIT (copiar o `LICENSE` do `pydei-studio`).
- Textos de interface do Studio só em `pydei/studio/strings.py`. A tela de teste e o script podem ter textos próprios. Código e identificadores em inglês; docs em português.
- Eventos da extensão levam JSON em texto (`jsonEncode` no Dart, `json.loads` no Python).
- Monaco: `accessibilitySupport: 'on'`, `ariaLabel: 'Code editor'` (padrão, sobrescrevível pela propriedade `aria_label`) e `<title>PyDEI editor</title>` na página.
- Host virtual `pydei.editor`, CSP `default-src 'self' 'unsafe-inline' 'unsafe-eval' blob: data:`.
- Commits em inglês, sem atribuição ao Claude; nunca `--no-verify`.

## Review Focus

1. **Studio rodado de uma pasta que tem `build/windows/*.exe`** (por exemplo, um projeto do usuário já compilado com `flet build`). O `flet_desktop` dá prioridade a essa pasta sobre o `FLET_VIEW_PATH`, então o Studio deve avisar e não abrir silenciosamente no executável errado. Teste em `client_warning` (Task 4).
2. **Monaco baixado pela metade** (rede caiu, pasta sem `VERSION`): conta como ausente e é baixado de novo. Teste em `monaco_installed` (Task 1).
3. **`monaco.json` com versão nova e integrity antiga** (atualização feita pela metade): o download aborta com mensagem que cita a versão. Teste `test_verify_integrity_mismatch_names_version` (Task 1).
4. **Pasta do arquivo de teste sem permissão ou arquivo que não é UTF-8 na tela de teste:** mostrar o erro na tela, sem travar (Task 3, verificação manual).
5. **`index.html` alterado sem mudar o Dart:** como a página é servida a partir do pacote Python, não exige recompilar o cliente. A impressão só cobre `flutter/` e `client/` (teste em `fingerprint`, Task 1).

---

### Task 1: Pacote `pydei-editor` e lógica sem Flet

**Files:**
- Create: `packages/pydei-editor/pyproject.toml`, `packages/pydei-editor/LICENSE`, `packages/pydei-editor/monaco.json`, `packages/pydei-editor/src/pydei/editor/__init__.py`, `packages/pydei-editor/src/pydei/editor/client.py`
- Test: `packages/pydei-editor/tests/test_client.py`
- Modify: `pyproject.toml` (raiz: dependência e `[tool.uv.sources]`), `packages/pydei-studio/pyproject.toml` (dependência `pydei-editor`, `[tool.uv.sources]`), `.gitignore` (`packages/pydei-editor/src/pydei/editor/monaco/` e `packages/pydei-editor/client/pyproject.toml`), `uv.lock`

**Interfaces:**
- Produces, em `pydei.editor.client`:
  - `MonacoPin` (dataclass frozen: `version: str`, `integrity: str`, `tarball: str`)
  - `PACKAGE_DIR: Path`: pasta `packages/pydei-editor`
  - `MONACO_DIR: Path`: `src/pydei/editor/monaco`
  - `WEB_DIR: Path`: `src/pydei/editor/web`
  - `read_pin(path: Path) -> MonacoPin`
  - `verify_integrity(data: bytes, pin: MonacoPin) -> None`: levanta `IntegrityError(ValueError)` com a versão na mensagem
  - `monaco_installed(monaco_dir: Path, pin: MonacoPin) -> bool`: verdadeiro só se `monaco_dir/"VERSION"` tem `pin.version` e `monaco_dir/"vs"/"loader.js"` existe
  - `fingerprint(paths: list[Path]) -> str`: SHA-256 em hex sobre caminho relativo + bytes de cada arquivo, em ordem
  - `workspace_root() -> Path`: `PACKAGE_DIR.parents[1]`
  - `CLIENT_DIR_NAME = "studio-client"`
  - `find_client(root: Path) -> Path | None`: `root/"build"/"studio-client"` se `flet.exe` existe nela

- [ ] **Step 1:** criar o pacote (pyproject igual ao do `pydei-studio`: hatchling, `packages = ["src/pydei", "flutter"]`, `exclude = ["src/pydei/editor/monaco"]`; dependência `flet==1.1.4`), `monaco.json` com os três valores das Global Constraints, e ligar no workspace. Rodar `uv lock && uv sync`. Esperado: sem erro.
- [ ] **Step 2: escrever os testes que falham** em `tests/test_client.py`:

```python
def test_read_pin(tmp_path):  # json com version/integrity/tarball -> MonacoPin igual
def test_verify_integrity_ok():  # data=b"abc", integrity="sha512-"+b64(sha512(b"abc")) -> não levanta
def test_verify_integrity_mismatch_names_version():
    with pytest.raises(IntegrityError, match="0.58.0"): verify_integrity(b"x", pin_with_other_hash)
def test_monaco_installed_needs_version_and_loader(tmp_path):
    # vazio -> False; só VERSION certo -> False; VERSION certo + vs/loader.js -> True; VERSION "0.57.0" + loader -> False
def test_fingerprint_changes_with_content_and_ignores_other_files(tmp_path):
    # mesmo conteúdo -> mesmo hash; muda 1 byte -> outro hash; ordem da lista não muda o hash (ordenar por caminho)
def test_find_client(tmp_path):  # sem pasta -> None; pasta sem flet.exe -> None; com flet.exe -> a pasta
def test_pinned_monaco_json_is_valid():  # read_pin(PACKAGE_DIR/"monaco.json").version == "0.58.0" e integrity começa com "sha512-"
```

- [ ] **Step 3:** `uv run pytest packages/pydei-editor -v`. Esperado: FAIL (módulo inexistente).
- [ ] **Step 4:** implementar `client.py` com as assinaturas acima (`hashlib`, `base64`, `json`, `dataclasses`; sem `flet`).
- [ ] **Step 5:** `uv run pytest packages/pydei-editor -v` e `uv run pytest`. Esperado: os novos passam; a suíte toda continua como antes (a falha conhecida `test_sync_creates_working_venv`, se aparecer, já está em pendências).
- [ ] **Step 6: Commit** `feat(editor): add pydei-editor package with pinned Monaco and client lookup`

---

### Task 2: Script de build e projeto do cliente

**Files:**
- Create: `scripts/build_client.py`, `packages/pydei-editor/client/pyproject.toml`, `packages/pydei-editor/client/src/main.py`
- Create (mínimo, completado na Task 3): `packages/pydei-editor/flutter/pydei_editor/pubspec.yaml`, `packages/pydei-editor/flutter/pydei_editor/lib/pydei_editor.dart`, `packages/pydei-editor/flutter/pydei_editor/lib/src/extension.dart`

**Interfaces:**
- Consumes: tudo da Task 1.
- Produces: `scripts/build_client.py` com `main(argv: list[str] | None = None) -> int`; flags `--force`; saída `build/studio-client/flet.exe` (mais as DLLs e `data/`) e `build/studio-client/.stamp`.

Passos do script (ordem obrigatória):
1. `pin = read_pin(PACKAGE_DIR/"monaco.json")`. Se `not monaco_installed(MONACO_DIR, pin)`:
   - baixa `pin.tarball` (`urllib.request`, timeout de 60 s) e roda `verify_integrity`;
   - apaga `MONACO_DIR`;
   - extrai de `package/` só `min/vs/**`, `LICENSE` e `ThirdPartyNotices.txt` (com `tarfile` e filtro `"data"`), com `min/vs` virando `MONACO_DIR/vs`;
   - grava `VERSION` por último.
2. Faz a impressão de `PACKAGE_DIR/"flutter"` e `PACKAGE_DIR/"client"` (todos os arquivos, exceto as pastas `build/`). Se for igual a `.stamp` e `flet.exe` existir, sem `--force`: imprime "client up to date" e retorna 0.
3. Apaga `client/build/site-packages` e `client/build/flutter-packages`.
4. Roda `uv run --no-project --with flet-cli==1.1.4 --with flet==1.1.4 --with flet-desktop==1.1.4 flet build windows --yes --no-rich-output` com `cwd=client/`. Se falhar, imprime a dica de pré-requisitos (Build Tools com C++, Modo de Desenvolvedor) e retorna 1.
5. Copia `client/build/windows/` para `build/studio-client/` (substituindo), renomeia `pydei-studio-client.exe` para `flet.exe` e grava `.stamp`.

- [ ] **Step 1:** criar o projeto do cliente: `name = "pydei-studio-client"`, dependências `flet==1.1.4` e `pydei-editor @ file:///` + caminho absoluto (`../` não funciona no `flet build`; o script escreve o caminho real a partir de um modelo `pyproject.toml.in`, e o `pyproject.toml` gerado é ignorado pelo git), `[tool.flet.app] path = "src"`; `main.py` com `ft.run(lambda page: None)`. Criar a extensão Dart mínima (só `Extension` que devolve `null`), com `pubspec.yaml` igual ao do protótipo, trocando o nome para `pydei_editor`.
- [ ] **Step 2:** implementar `scripts/build_client.py`.
- [ ] **Step 3: verificar** `uv run python scripts/build_client.py`. Esperado: Monaco em `MONACO_DIR` com `VERSION` = `0.58.0`, `build/studio-client/flet.exe` existe, e o tempo fica registrado.
- [ ] **Step 4: verificar** de novo, sem mudanças. Esperado: "client up to date" em menos de 5 s.
- [ ] **Step 5: verificar a integridade:** trocar 1 caractere do `integrity` numa cópia temporária do `monaco.json` (apontada por `--pin <path>`, opção só para isso) e apagar o `VERSION`. Esperado: erro citando `0.58.0`, retorno 1, e a pasta do Monaco não fica pela metade.
- [ ] **Step 6: Commit** `build(editor): add client build script and client project`

---

### Task 3: Controle `CodeEditor`, extensão Dart, página do Monaco e tela de teste

**Files:**
- Create: `packages/pydei-editor/src/pydei/editor/control.py`, `packages/pydei-editor/src/pydei/editor/web/index.html`, `packages/pydei-editor/src/pydei/editor/demo.py`
- Modify: `packages/pydei-editor/flutter/pydei_editor/lib/src/extension.dart`, `packages/pydei-editor/src/pydei/editor/__init__.py` (exporta `CodeEditor`)
- Test: `packages/pydei-editor/tests/test_control.py`

**Interfaces:**
- Consumes: `WEB_DIR`, `MONACO_DIR` (Task 1); o cliente da Task 2.
- Produces: `pydei.editor.CodeEditor(ft.LayoutControl)`, tipo Flet `"PydeiCodeEditor"`:
  - Propriedades:
    - `value: str = ""` (texto inicial);
    - `dark: bool = True`;
    - `read_only: bool = False`;
    - `shortcuts: list[str] = []`, no formato do Monaco, por exemplo `"ctrl+s"`, `"f12"`, `"alt+left"`;
    - `aria_label: str = "Code editor"`;
    - `web_dir: str` e `monaco_dir: str`, preenchidas no construtor com `WEB_DIR` e `MONACO_DIR` se vazias.
  - Eventos, todos com `e.data` em JSON:
    - `on_ready`;
    - `on_change`, com `{"version": int}`;
    - `on_shortcut`, com `{"key": str}`.
  - Métodos `async`:
    - `get_value() -> str`;
    - `set_value(text: str) -> None`;
    - `focus() -> None`.

Notas de implementação (o restante é como no protótipo `spikes/editor-monaco/`):
- **Dart:**
  - dois hosts virtuais: `pydei.editor` mapeia `web_dir` (a página) e `pydei.monaco` mapeia `monaco_dir`. O `require.config` usa `paths: { vs: 'https://pydei.monaco/vs' }`, e a CSP inclui `https://pydei.monaco` em `default-src`;
  - envolver o `Webview` num `Focus(onFocusChange: (f) { if (f) _wv.focus(); })`;
  - mudanças de `dark`, `read_only` e `shortcuts` viram mensagens para a página.
- **JavaScript:**
  - para cada atalho, `addCommand` com a tradução da string para `KeyMod`/`KeyCode` (ctrl, shift, alt, letras, F1 a F12, setas);
  - `onDidChangeModelContent` posta `change` com `model.getVersionId()`.

- [ ] **Step 1: testes que falham** em `test_control.py`:

```python
def test_defaults_fill_asset_dirs():  # CodeEditor().web_dir == str(WEB_DIR) and monaco_dir == str(MONACO_DIR); aria_label == "Code editor"
async def test_get_value_invokes_request(monkeypatch):
    # substituir _invoke_method por um falso que registra (name, arguments) e devolve json.dumps("abc")
    # await ed.get_value() == "abc"; o falso recebeu name == "request" e json.loads(arguments["json"])["op"] == "get_value"
async def test_set_value_posts_message(monkeypatch):  # name == "post"; mensagem {"type": "set_value", "text": "x"}
```

- [ ] **Step 2:** `uv run pytest packages/pydei-editor/tests/test_control.py -v`. Esperado: FAIL.
- [ ] **Step 3:** implementar `control.py`, o `index.html` e o `extension.dart`.
- [ ] **Step 4:** `uv run pytest packages/pydei-editor -v`. Esperado: PASS.
- [ ] **Step 5:** implementar `demo.py`: `uv run python -m pydei.editor.demo [arquivo]`. Lê bytes, tira o BOM, decodifica UTF-8 (erro → mostra a mensagem na tela) e aponta `FLET_VIEW_PATH` para `find_client(workspace_root())` antes de `ft.run`; sem cliente ou sem Monaco, imprime como gerar e sai com 1. A tela tem:
  - o campo Flet "Flet field" no topo;
  - os botões "Toggle theme" e "Read back", que mostra o tamanho e se tem CRLF num `Text`;
  - o editor com `shortcuts=["ctrl+s"]`, e `on_shortcut` mostrando "ctrl+s received".
- [ ] **Step 6:** `uv run python scripts/build_client.py` (recompila, porque o Dart mudou) e **verificar manualmente** `uv run python -m pydei.editor.demo examples/hello/src/forms/main_window.py`:
  - destaque de sintaxe aparece;
  - "Toggle theme" troca o tema do editor;
  - "Read back" mostra o tamanho;
  - Ctrl+S dentro do editor mostra "ctrl+s received";
  - Tab a partir do "Flet field" coloca o cursor no editor.
- [ ] **Step 7: Commit** `feat(editor): add Monaco CodeEditor control, extension and demo`

---

### Task 4: Studio abrindo no cliente compilado

**Files:**
- Modify: `packages/pydei-studio/src/pydei/studio/__main__.py`, `packages/pydei-studio/src/pydei/studio/strings.py`
- Create: `packages/pydei-studio/src/pydei/studio/client.py`
- Test: `packages/pydei-studio/tests/test_client.py`

**Interfaces:**
- Consumes: `find_client`, `workspace_root`, `monaco_installed`, `read_pin`, `MONACO_DIR`, `PACKAGE_DIR` (Task 1).
- Produces:
  - `configure_client(env: dict[str, str], root: Path, cwd: Path) -> str | None`: grava `env["FLET_VIEW_PATH"]` com a pasta do cliente quando ele existe, e devolve um aviso (texto de `strings.py`) ou `None`.
  - Avisos, em ordem de prioridade:
    - `CLIENT_MISSING`, quando não há cliente;
    - `MONACO_MISSING`, quando há cliente mas o Monaco não está instalado;
    - `CLIENT_SHADOWED`, quando `cwd/"build"/"windows"` contém um `.exe`.

- [ ] **Step 1: testes que falham:**

```python
def test_sets_view_path_when_client_exists(tmp_path):  # env["FLET_VIEW_PATH"] == str(root/"build"/"studio-client"); retorno None (com Monaco instalado)
def test_warns_when_client_missing(tmp_path):  # retorno == strings.CLIENT_MISSING; "FLET_VIEW_PATH" not in env
def test_warns_when_monaco_missing(tmp_path):  # cliente existe, Monaco não -> strings.MONACO_MISSING
def test_warns_when_cwd_build_windows_shadows_client(tmp_path):  # cwd/build/windows/x.exe -> strings.CLIENT_SHADOWED
```

Textos (inglês, em `strings.py`):
- `CLIENT_MISSING = "PyDEI editor client not built. Run: uv run python scripts/build_client.py"`;
- `MONACO_MISSING = "Monaco editor files missing. Run: uv run python scripts/build_client.py"`;
- `CLIENT_SHADOWED = "A build/windows folder in the current directory overrides the PyDEI client. Run the Studio from another folder."`.

Para "Monaco instalado" nos testes, `configure_client` recebe também `monaco_dir: Path` e `pin` como parâmetros com valor padrão. Assinatura final: `configure_client(env, root, cwd, monaco_dir=MONACO_DIR, pin=None)`, e `pin=None` lê o `monaco.json`.

- [ ] **Step 2:** `uv run pytest packages/pydei-studio/tests/test_client.py -v`. Esperado: FAIL.
- [ ] **Step 3:** implementar `client.py` e chamar `configure_client(os.environ, workspace_root(), Path.cwd())` no `main()` do `__main__`, antes do `ft.run`; se houver aviso, imprimir em `stderr`.
- [ ] **Step 4:** `uv run pytest`. Esperado: PASS (fora a falha conhecida).
- [ ] **Step 5: verificar manualmente:**
  - `uv run pydei-studio examples/hello` abre, e o processo da janela é `build\studio-client\flet.exe` (`Get-Process flet | Select Path`);
  - renomeando temporariamente `build/studio-client`, abre no cliente padrão e imprime `CLIENT_MISSING`.
- [ ] **Step 6: Commit** `feat(studio): open the Studio on the compiled PyDEI client`

---

### Task 5: Testes manuais pendentes, guia de operação e documentos

**Files:**
- Create: `docs/operacao/monaco.md`
- Modify: `mkdocs.yml` (nav: `- Operação: - Atualizar o Monaco: operacao/monaco.md`), `docs/desenvolvimento/specs/2026-12-08-studio-client-design.md` (seção `## Resultados`), `docs/pendencias.md`, `docs/desenvolvimento/requisitos-do-projeto.md` (§23.1, linha "Editor de código": acrescentar o pacote `pydei-editor` e `scripts/build_client.py`), `docs/desenvolvimento/especificacao-tecnica-do-prototipo.md` (§13: item 22), `TAREFAS02.md` (4.1 Concluída), `CLAUDE.md` (Commands: `uv run python scripts/build_client.py` e `uv run python -m pydei.editor.demo`; Architecture: a linha do `pydei-editor` na tabela de pacotes)

- [ ] **Step 1: testes manuais na tela de teste**, cada um registrado na spec com data:
  - **(a) Narrador:** feito pelo dono, que responde se lê a linha e o rótulo "Code editor";
  - **(b) sem rede:** o dono desliga o Wi-Fi/cabo, ou o teste roda com o adaptador desativado via `netsh` se o dono autorizar;
  - **(c) redimensionar:** 900×600 → 1400×850, com captura;
  - **(d) memória:** soma do `WorkingSet64` de `flet.exe`, `msedgewebview2.exe` (filhos do cliente) e `python.exe`, com `sample_2000.py`.
- [ ] **Step 2:** escrever `docs/operacao/monaco.md` com as seções do design: onde está fixado; como ver a versão instalada; como ver se há versão nova; checklist de compatibilidade (AMD `loader.js`, APIs usadas pelo `index.html` listadas uma a uma, WebView2, Flutter/Dart do Flet e `webview_flutter_windows`, licença/ThirdPartyNotices); passo a passo para atualizar, com o comando para o integrity: `curl -s https://registry.npmjs.org/monaco-editor/<versão> | python -c "import json,sys;print(json.load(sys.stdin)['dist']['integrity'])"`; e o roteiro de teste manual (o mesmo do Step 6 da Task 3, mais o Narrador).
- [ ] **Step 3:** atualizar os outros documentos da lista. Em `pendencias.md`: tirar as quatro pendências da tarefa 4 que forem resolvidas e acrescentar "avisos de terceiros do Monaco e do `webview_flutter_windows` na distribuição" (0.5) e o que mais sobrar.
- [ ] **Step 4: verificar** `uv run --group docs mkdocs build --strict`, `uv run ruff check . && uv run ruff format --check .`, `uv run pytest` e `graphify update .`. Esperado: tudo passa (fora a falha conhecida).
- [ ] **Step 5: Commit** `docs: Monaco operations guide and task 4.1 results`
