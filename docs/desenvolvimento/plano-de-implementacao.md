# PyDEI 0.1 (Protótipo): Plano de Implementação

> **Para agentes:** SUB-SKILL OBRIGATÓRIA: use superpowers:subagent-driven-development (recomendado) ou superpowers:executing-plans para implementar este plano tarefa por tarefa. Os passos usam caixas de seleção (`- [ ]`) para acompanhamento.

**Objetivo:** construir a versão 0.1 do PyDEI: Core, Designer (lógica), Runtime em Flet e um Studio mínimo, capazes de desenhar, salvar e executar um formulário com eventos síncronos e assíncronos.

**Arquitetura:** workspace `uv` com quatro pacotes que compartilham o namespace `pydei` (`pydei.core`, `pydei.designer`, `pydei.runtime`, `pydei.studio`). O Core e o Designer não importam Flet e são cobertos 100% por testes. O Runtime traduz o `.pydeiform` para controles Flet. O Studio é a interface Flet sobre o Designer e o Runtime.

**Tecnologias:** Python ≥ 3.12, uv, hatchling, Pydantic v2, parso, Flet 1.1.4, pytest, pytest-cov, ruff.

**Especificação:** [Especificação Técnica do Protótipo](especificacao-tecnica-do-prototipo.md). Requisitos: [Requisitos do Projeto](requisitos-do-projeto.md). Leia os dois antes de começar.

## Restrições globais

- `requires-python = ">=3.12"` em todos os pacotes; testes em 3.12 e 3.14.
- Licenças: `pydei-core` e `pydei-runtime` = MIT-0; `pydei-designer` e `pydei-studio` = MIT. Copyright: "Lário Diniz".
- `pydei.core` e `pydei.designer` nunca importam `flet`.
- Versões fixadas com `==`: `flet==1.1.4`, `flet-desktop==1.1.4`, `parso==0.8.7`; Pydantic e demais dependências: a versão 2.x mais recente no momento da Tarefa 1, fixada com `==`.
- Código, identificadores, mensagens de commit e textos da interface em inglês. Textos da interface do Studio ficam todos em `pydei/studio/strings.py`.
- Arquivos gerados (`.pydeiform`, `_ui.py`): UTF-8 sem BOM, LF, quebra de linha final.
- Todos os comandos rodam a partir da raiz `E:\PyDEI`, no Git Bash ou PowerShell.
- Commits no branch `feature/v0.1-prototype`, criado a partir de `develop` na Tarefa 1.

## Foco de revisão

Situações que a especificação implica, mas não detalha, e que mais provavelmente afetariam um usuário. Cada uma tem teste na tarefa indicada:

1. **`.pydeiform` editado fora do Studio com CRLF ou BOM** (ex.: salvo pelo Bloco de Notas): deve abrir normalmente; ao salvar, volta ao formato canônico. → Tarefa 4.
2. **Projeto em pasta com espaço e acentos** (ex.: `C:\Meus Projetos\Cadastro Ação`): criar, abrir, salvar e executar devem funcionar. → Tarefas 10 e 13.
3. **Nome de componente que colide com a classe base** (`page`, `controls`, `components`, nomes começando com `_` ou `on_`): deve ser recusado, porque sobrescreveria atributos do `Form` ou métodos de evento. → Tarefa 5.
4. **`.py` do usuário com erro de sintaxe em outro trecho** ao criar um método de evento: se a classe for localizada, o método é inserido e o resto fica intacto; se não, erro claro e arquivo inalterado. → Tarefa 9.
5. **`.py` do usuário apagado ou renomeado** ao criar um método de evento: erro claro, nada é criado silenciosamente em outro lugar. → Tarefa 9.

---

## Mapa de arquivos

```text
pyproject.toml                         # raiz do workspace
.gitignore
LICENSE                                # MIT
THIRD_PARTY_LICENSES.md
packages/
  pydei-core/
    pyproject.toml, LICENSE (MIT-0)
    src/pydei/core/
      __init__.py                      # reexporta a API pública do Core
      registry.py                      # PropSpec, ComponentSpec, REGISTRY
      model.py                         # Node, FormDocument (Pydantic)
      validation.py                    # Issue, validate(), is_valid_name()
      serialization.py                 # dumps(), loads(), load_form(), save_form(), FormError
      schema.py                        # build_json_schema()
      schema/pydeiform-1.schema.json   # JSON Schema publicado
    tests/
  pydei-designer/
    pyproject.toml, LICENSE (MIT)
    src/pydei/designer/
      __init__.py
      names.py                         # conversões e geração de nomes
      ops.py                           # operações sobre o documento
      codegen.py                       # geração do _ui.py
      code.py                          # ensure_method() com parso
      project.py                       # Project, create_project(), create_form(), load_project()
    tests/
  pydei-runtime/
    pyproject.toml, LICENSE (MIT-0)
    src/pydei/runtime/
      __init__.py                      # Form, run, Event
      updates.py                       # set_loop(), request_update()
      renderer.py                      # build_control(), apply_prop(), EVENT_ATTRS
      components.py                    # Component e subclasses tipadas
      events.py                        # Event, dispatch()
      form.py                          # classe base Form
      app.py                           # run()
    tests/
  pydei-studio/
    pyproject.toml, LICENSE (MIT)
    src/pydei/studio/
      __init__.py
      __main__.py                      # main(): ponto de entrada `pydei-studio`
      strings.py                       # TEXT: dict[str, str]
      state.py                         # StudioState (sem Flet)
      runner.py                        # AppRunner (sem Flet)
      design_area.py                   # área de design
      tree.py                          # árvore de componentes
      inspector.py                     # Object Inspector
      window.py                        # montagem da janela e barra de ferramentas
    tests/
examples/hello/                        # criado pelo Studio na Tarefa 16
```

---

### Tarefa 1: Fundação do repositório

**Arquivos:**
- Criar: `pyproject.toml`, `LICENSE`, `THIRD_PARTY_LICENSES.md`
- Criar: `packages/<pacote>/pyproject.toml`, `packages/<pacote>/LICENSE`, `packages/<pacote>/src/pydei/<módulo>/__init__.py`, para os quatro pacotes
- Teste: `packages/pydei-core/tests/test_boundaries.py`

**Interfaces:**
- Produz: os módulos importáveis `pydei.core`, `pydei.designer`, `pydei.runtime`, `pydei.studio`; o comando `uv run pytest`.

- [ ] **Passo 1: Versionar os documentos e criar o branch**

```bash
git switch develop
git add .gitignore CLAUDE.md mkdocs.yml docs
git commit -m "docs: add requirements, prototype spec and implementation plan"
git switch -c feature/v0.1-prototype
```

A pasta `.claude/` **não** é versionada.

- [ ] **Passo 2: Instalar o uv e os Pythons de teste**

Run: `python -m pip install uv && uv python install 3.12 3.14`
Esperado: `uv --version` mostra a versão instalada.

- [ ] **Passo 3: Criar a raiz do workspace**

Já existe um `pyproject.toml` na raiz, criado com Poetry. Ele deve ser **substituído por inteiro** pelo conteúdo abaixo: o projeto usa `uv` (§4.4 dos requisitos) e Python a partir do 3.12. Os dados de autor dele passam para os quatro pacotes (Passo 4).

`pyproject.toml` da raiz:

```toml
[project]
name = "pydei-workspace"
version = "0.0.0"
requires-python = ">=3.12"
dependencies = ["pydei-core", "pydei-designer", "pydei-runtime", "pydei-studio"]

[tool.uv]
package = false

[tool.uv.workspace]
members = ["packages/*"]

[tool.uv.sources]
pydei-core = { workspace = true }
pydei-designer = { workspace = true }
pydei-runtime = { workspace = true }
pydei-studio = { workspace = true }

[dependency-groups]
dev = ["pytest", "pytest-cov", "ruff"]
docs = ["mkdocs==1.6.1", "mkdocs-material==9.8.2"]

[tool.pytest.ini_options]
testpaths = ["packages"]
addopts = "--import-mode=importlib"

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]
```

O `.gitignore` da raiz já existe (versionado no Passo 1); não precisa ser alterado.

- [ ] **Passo 4: Criar os quatro pacotes**

Cada `packages/<pacote>/pyproject.toml` segue este modelo (troque nome, licença e dependências):

```toml
[project]
name = "pydei-core"
version = "0.1.0"
requires-python = ">=3.12"
authors = [{ name = "Lário Diniz", email = "lario.developer@gmail.com" }]
license = "MIT-0"
license-files = ["LICENSE"]
dependencies = ["pydantic==<versão fixada>"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/pydei"]
```

| Pacote | Licença | Dependências |
|---|---|---|
| `pydei-core` | MIT-0 | `pydantic` |
| `pydei-designer` | MIT | `pydei-core`, `parso==0.8.7` |
| `pydei-runtime` | MIT-0 | `pydei-core`, `flet==1.1.4` |
| `pydei-studio` | MIT | `pydei-designer`, `pydei-runtime`, `flet==1.1.4`, `flet-desktop==1.1.4`; script `pydei-studio = "pydei.studio.__main__:main"` |

Os pacotes que dependem de outros do workspace declaram `[tool.uv.sources] pydei-core = { workspace = true }` (e assim por diante).

**Não** crie `src/pydei/__init__.py`: `pydei` é namespace package. Crie apenas `src/pydei/<módulo>/__init__.py`, vazio.

Licenças: `LICENSE` com o texto MIT ou MIT-0 oficial (SPDX), com "Copyright (c) 2026 Lário Diniz". `THIRD_PARTY_LICENSES.md` lista: Flet e flet-desktop (Apache-2.0), Flutter (BSD-3-Clause, embutido no cliente desktop do Flet), Pydantic e pydantic-core (MIT), parso (MIT).

- [ ] **Passo 5: Escrever o teste de fronteira**

```python
# packages/pydei-core/tests/test_boundaries.py
import subprocess
import sys

import pytest


@pytest.mark.parametrize("module", ["pydei.core", "pydei.designer"])
def test_module_does_not_import_flet(module):
    code = f"import sys, {module}; assert 'flet' not in sys.modules, sorted(sys.modules)"
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
```

- [ ] **Passo 6: Sincronizar e rodar**

Run: `uv sync --all-groups && uv run pytest -v && uv run ruff check . && uv run ruff format --check . && uv run mkdocs build --strict`
Esperado: 2 testes passam; ruff sem erros; o site de documentação é gerado em `site/` sem avisos.

- [ ] **Passo 7: Commit**

```bash
git add -A
git commit -m "chore: set up uv workspace with core, designer, runtime and studio packages"
```

---

### Tarefa 2: Validação dos riscos técnicos

Testes descartáveis na pasta `spikes/` (ignorada pelo git). O resultado de cada um é registrado na seção 12 da especificação.

**Arquivos:**
- Criar (descartáveis): `spikes/drag_nested.py`, `spikes/thread_update.py`, `spikes/parso_syntax.py`
- Modificar: `docs/desenvolvimento/especificacao-tecnica-do-prototipo.md`, seção 12 (resultados)

- [ ] **Passo 1: Arrastar e soltar aninhado no Flet**

Escreva uma janela com: uma paleta com um `ft.Draggable(group="component")`; uma `ft.Column` com três faixas `ft.DragTarget(group="component")` entre dois itens, sendo que cada item também é um `ft.Draggable` dentro de outro `DragTarget`. Confirme manualmente:

- soltar da paleta numa faixa dispara o `on_accept` da faixa certa;
- arrastar um item existente para uma faixa também funciona;
- no `on_accept`, o `Draggable` solto chega em `e.src`, e `e.src.data` traz o valor definido nele (comportamento documentado no Flet 1.1; confirme na prática);
- `on_will_accept` e `on_leave` permitem destacar a faixa.

Run: `uv run python spikes/drag_nested.py`

- [ ] **Passo 2: Atualização de tela a partir de thread de trabalho**

Escreva uma janela com um `ft.Text` e dois botões: um handler `async def` que espera 3 s com `asyncio.sleep` e muda o texto; e um handler que chama `await asyncio.to_thread(work)`, em que `work` usa `time.sleep(3)` e muda o texto via `loop.call_soon_threadsafe(text.update)`, depois de alterar `text.value`. Durante a espera, um `ft.TextField` deve continuar aceitando digitação.

Confirme também se o Flet 1.1.4 aceita `ft.run` com função principal `async def` e anote.

Run: `uv run python spikes/thread_update.py`

- [ ] **Passo 3: parso com sintaxe recente**

Script que analisa com `parso.parse(code, version="3.14")` (e `"3.13"`) um código com: `type Alias = list[int]`, classe genérica `class Box[T]:`, f-string aninhada (PEP 701) e `except*`. Para cada caso, imprime se `tree.iter_classdefs()` encontra a classe e se `tree.get_code() == code`.

Run: `uv run python spikes/parso_syntax.py`
Esperado: todas as classes encontradas e `get_code()` idêntico. Se `version="3.14"` não for aceito, teste sem `version` e anote.

- [ ] **Passo 4: Registrar resultados e decidir**

Na seção 12 da especificação, acrescente uma coluna "Resultado" para cada risco. Se algum risco falhar, aplique o plano B da própria seção 12 e ajuste a tarefa afetada (14, 12 ou 9) antes de começá-la.

- [ ] **Passo 5: Commit**

```bash
git add docs/desenvolvimento/especificacao-tecnica-do-prototipo.md
git commit -m "docs: record results of technical risk validation"
```

---

### Tarefa 3: Registro de componentes

**Arquivos:**
- Criar: `packages/pydei-core/src/pydei/core/registry.py`
- Teste: `packages/pydei-core/tests/test_registry.py`

**Interfaces:**
- Produz:
  - `PropSpec(name: str, type: type, default: object, choices: tuple[str, ...] | None = None)` (dataclass frozen)
  - `ComponentSpec(type: str, category: str, is_container: bool, props: tuple[PropSpec, ...], events: tuple[str, ...])` (dataclass frozen), com o método `prop(name: str) -> PropSpec | None`
  - `MAIN_AXIS = ("start", "center", "end", "space_between", "space_around", "space_evenly")`
  - `CROSS_AXIS = ("start", "center", "end", "stretch")`
  - `REGISTRY: dict[str, ComponentSpec]`
  - `get_spec(type_name: str) -> ComponentSpec | None`

Componentes, na ordem `(nome, tipo, padrão, choices)`:

| Tipo | Categoria | Container | Propriedades | Eventos |
|---|---|---|---|---|
| `Form` | `Containers` | sim | `title` str `""`; `width` int `800`; `height` int `600` | `on_load` |
| `Column` | `Layouts` | sim | `spacing` int `10`; `alignment` str `"start"` MAIN_AXIS; `horizontal_alignment` str `"start"` CROSS_AXIS; `expand` bool `False`; `scroll` bool `False` | — |
| `Row` | `Layouts` | sim | `spacing` int `10`; `alignment` str `"start"` MAIN_AXIS; `vertical_alignment` str `"center"` CROSS_AXIS; `expand` bool `False`; `wrap` bool `False` | — |
| `Label` | `Basic Controls` | não | `value` str `"Label"`; `size` int `14`; `bold` bool `False`; `expand` bool `False` | — |
| `Button` | `Buttons` | não | `text` str `"Button"`; `disabled` bool `False`; `expand` bool `False` | `on_click` |
| `TextField` | `Inputs` | não | `value` str `""`; `label` str `""`; `hint` str `""`; `password` bool `False`; `disabled` bool `False`; `expand` bool `False` | `on_change`, `on_submit` |

Os padrões `"Label"` e `"Button"` existem para que um componente recém-adicionado apareça na área de design. Essa é uma decisão deste plano.

- [ ] **Passo 1: Escrever os testes**

```python
from pydei.core.registry import CROSS_AXIS, MAIN_AXIS, REGISTRY, get_spec


def test_registry_has_prototype_components():
    assert set(REGISTRY) == {"Form", "Column", "Row", "Label", "Button", "TextField"}


def test_containers():
    assert {t for t, s in REGISTRY.items() if s.is_container} == {"Form", "Column", "Row"}


def test_button_spec():
    spec = get_spec("Button")
    assert spec.category == "Buttons"
    assert spec.events == ("on_click",)
    assert spec.prop("text").default == "Button"
    assert spec.prop("missing") is None


def test_alignment_choices():
    assert get_spec("Column").prop("alignment").choices == MAIN_AXIS
    assert get_spec("Row").prop("vertical_alignment").choices == CROSS_AXIS
    assert get_spec("Row").prop("vertical_alignment").default == "center"


def test_unknown_type():
    assert get_spec("Slider") is None


def test_defaults_match_types_and_choices():
    for spec in REGISTRY.values():
        for p in spec.props:
            assert type(p.default) is p.type, (spec.type, p.name)
            if p.choices:
                assert p.default in p.choices
```

- [ ] **Passo 2: Rodar e ver falhar**

Run: `uv run pytest packages/pydei-core/tests/test_registry.py -v`
Esperado: FAIL com `ModuleNotFoundError: No module named 'pydei.core.registry'`.

- [ ] **Passo 3: Implementar `registry.py`** conforme a tabela.

- [ ] **Passo 4: Rodar e ver passar**

Run: `uv run pytest packages/pydei-core/tests/test_registry.py -v`
Esperado: PASS.

- [ ] **Passo 5: Commit**

```bash
git add packages/pydei-core
git commit -m "feat(core): add component registry for prototype components"
```

---

### Tarefa 4: Modelo e serialização determinística

**Arquivos:**
- Criar: `packages/pydei-core/src/pydei/core/model.py`, `packages/pydei-core/src/pydei/core/serialization.py`
- Teste: `packages/pydei-core/tests/test_serialization.py`

**Interfaces:**
- Consome: `get_spec` (Tarefa 3).
- Produz:
  - `SCHEMA_VERSION = 1`
  - `Node(BaseModel)`: `id: str`, `type: str`, `name: str`, `props: dict[str, Any] = {}`, `events: dict[str, str] = {}`, `children: list[Node] = []`; `model_config = ConfigDict(extra="allow")`
  - `FormDocument(BaseModel)`: `schema_version: int`, `form: Node`, `metadata: dict[str, Any] = {}`; `extra="allow"`
  - `FormDocument.iter_nodes() -> Iterator[Node]` (percurso em profundidade, começando pelo `form`)
  - `dumps(doc: FormDocument) -> str`
  - `loads(text: str) -> FormDocument` (gera `FormError` em JSON ou estrutura inválida)
  - `FormError(Exception)`, com o atributo `issues: list[Issue]` (o `Issue` é definido na Tarefa 5; nesta tarefa, `FormError` aceita uma lista vazia ou uma mensagem)

`dumps` monta o dicionário manualmente, sem `model_dump` direto, para garantir a ordem da seção 4.3 da especificação:

- documento: `schema_version`, `form`, `metadata`, depois extras em ordem alfabética;
- nó: `id`, `type`, `name`, `props`, `events`, `children`, depois extras em ordem alfabética;
- `props`, `events` e `metadata` com chaves ordenadas;
- propriedades cujo valor é igual ao padrão do registro são omitidas (tipos desconhecidos mantêm tudo);
- `json.dumps(..., indent=2, ensure_ascii=False)` mais `"\n"`.

`loads` aceita BOM UTF-8 inicial e CRLF.

- [ ] **Passo 1: Escrever os testes**

Crie em `packages/pydei-core/tests/data/canonical.pydeiform` exatamente o JSON da seção 4.1 da especificação (com `spacing: 20`).

```python
from pathlib import Path

import pytest

from pydei.core.serialization import FormError, dumps, loads

DATA = Path(__file__).parent / "data"
CANONICAL = (DATA / "canonical.pydeiform").read_text(encoding="utf-8")


def test_round_trip_is_byte_identical():
    assert dumps(loads(CANONICAL)) == CANONICAL


def test_output_format():
    out = dumps(loads(CANONICAL))
    assert out.endswith("}\n") and "\r" not in out
    assert out.index('"id"') < out.index('"type"') < out.index('"name"') < out.index('"props"')


def test_default_props_are_omitted():
    doc = loads(CANONICAL)
    doc.form.children[0].props["spacing"] = 10  # padrão do Column
    assert '"spacing"' not in dumps(doc)


def test_unknown_fields_are_preserved_after_known_ones():
    text = CANONICAL.replace('"schema_version": 1,', '"schema_version": 1,\n  "zeta": {"a": 1},')
    out = dumps(loads(text))
    assert '"zeta"' in out and out.index('"metadata"') < out.index('"zeta"')


def test_unknown_component_type_keeps_all_props():
    doc = loads(CANONICAL)
    doc.form.children[0].children[0].type = "Slider"
    doc.form.children[0].children[0].props = {"value": "Label"}
    assert '"value": "Label"' in dumps(doc)


def test_non_ascii_is_not_escaped():
    doc = loads(CANONICAL)
    doc.form.props["title"] = "Cadastro Ação"
    assert "Cadastro Ação" in dumps(doc)


def test_loads_accepts_bom_and_crlf():  # Foco de revisão 1
    text = "\ufeff" + CANONICAL.replace("\n", "\r\n")
    assert dumps(loads(text)) == CANONICAL


def test_iter_nodes_depth_first():
    names = [n.name for n in loads(CANONICAL).iter_nodes()]
    assert names == ["main_window", "column1", "label1", "button1"]


@pytest.mark.parametrize("text", ["not json", "[]", '{"schema_version": 1}'])
def test_invalid_input_raises_form_error(text):
    with pytest.raises(FormError):
        loads(text)
```

- [ ] **Passo 2: Rodar e ver falhar**

Run: `uv run pytest packages/pydei-core/tests/test_serialization.py -v`
Esperado: FAIL com `ModuleNotFoundError`.

- [ ] **Passo 3: Implementar `model.py` e `serialization.py`** conforme as interfaces.

- [ ] **Passo 4: Rodar e ver passar**

Run: `uv run pytest packages/pydei-core/tests/test_serialization.py -v`
Esperado: PASS.

- [ ] **Passo 5: Commit**

```bash
git add packages/pydei-core
git commit -m "feat(core): add form model and deterministic serialization"
```

---

### Tarefa 5: Validação e leitura/gravação de arquivos

**Arquivos:**
- Criar: `packages/pydei-core/src/pydei/core/validation.py`
- Modificar: `packages/pydei-core/src/pydei/core/serialization.py` (adicionar `load_form`, `save_form`)
- Modificar: `packages/pydei-core/src/pydei/core/__init__.py` (reexportar a API pública)
- Teste: `packages/pydei-core/tests/test_validation.py`

**Interfaces:**
- Consome: `Node`, `FormDocument`, `dumps`, `loads`, `get_spec`.
- Produz:
  - `Issue(severity: Literal["error", "warning"], path: str, message: str)` (dataclass frozen)
  - `RESERVED_NAMES = frozenset({"components", "controls", "page"})`
  - `is_valid_name(name: str) -> bool`: identificador Python, não é palavra reservada nem soft keyword (`keyword.iskeyword`, `keyword.issoftkeyword`), não está em `RESERVED_NAMES`, não começa com `_` nem com `on_`.
  - `validate(doc: FormDocument) -> list[Issue]`
  - `load_form(path: Path) -> tuple[FormDocument, list[Issue]]`: lê, valida, gera `FormError(issues)` se houver qualquer erro, devolve os avisos. Se `form.name != path.stem`, corrige para `path.stem` e acrescenta um aviso.
  - `save_form(doc: FormDocument, path: Path) -> None`: grava `dumps(doc)` com `newline=""` e UTF-8.
  - `pydei/core/__init__.py` exporta: `Node`, `FormDocument`, `SCHEMA_VERSION`, `Issue`, `FormError`, `validate`, `is_valid_name`, `dumps`, `loads`, `load_form`, `save_form`, `REGISTRY`, `get_spec`, `PropSpec`, `ComponentSpec`.

Formato do caminho: `form`, `form.children[0]`, `form.children[0].children[1].name`, `form.props.width`, `form.events.on_load`.

Regras de `validate` (seção 4.4 da especificação, mais as regras deste plano):

| Situação | Severidade |
|---|---|
| `schema_version` diferente de 1 (maior: "created by a newer version of PyDEI") | error |
| raiz com `type` diferente de `Form` | error |
| `id` que não é UUID, ou repetido | error |
| nome inválido (`is_valid_name`) ou repetido | error |
| filhos em tipo conhecido que não é container | error |
| propriedade com tipo errado: `int` rejeita `bool`; `float` aceita `int`; `str` exige `str` | error |
| valor fora de `choices` | error |
| nome de método de evento que não é identificador válido | error |
| tipo de componente desconhecido | warning |
| propriedade ou evento desconhecido em tipo conhecido | warning |

O nome do `Form` é validado com `is_valid_name`, com uma exceção: pode coincidir com `path.stem` em snake_case.

- [ ] **Passo 1: Escrever os testes**

```python
import uuid
from pathlib import Path

import pytest

from pydei.core import FormDocument, FormError, Node, is_valid_name, load_form, save_form, validate


def node(type_, name, **kw):
    return Node(id=str(uuid.uuid4()), type=type_, name=name, **kw)


def doc_with(*children):
    root = node("Form", "main_window", children=[node("Column", "column1", children=list(children))])
    return FormDocument(schema_version=1, form=root)


def errors(doc):
    return [(i.path, i.message) for i in validate(doc) if i.severity == "error"]


def test_valid_document_has_no_issues():
    assert validate(doc_with(node("Button", "button1", events={"on_click": "on_button1_click"}))) == []


@pytest.mark.parametrize("name", ["class", "match", "_x", "on_click", "page", "controls", "components", "1a", "a-b", ""])
def test_invalid_names(name):  # Foco de revisão 3
    assert not is_valid_name(name)


def test_valid_name():
    assert is_valid_name("button1") and is_valid_name("Title_Label")


def test_duplicate_name_and_id():
    a = node("Label", "label1")
    b = node("Label", "label1")
    b.id = a.id
    paths = [p for p, _ in errors(doc_with(a, b))]
    assert "form.children[0].children[1].name" in paths
    assert "form.children[0].children[1].id" in paths


def test_children_in_non_container():
    bad = node("Button", "button1", children=[node("Label", "label1")])
    assert errors(doc_with(bad))[0][0] == "form.children[0].children[0].children"


@pytest.mark.parametrize("props", [{"size": True}, {"size": "14"}, {"value": 3}, {"bold": 1}])
def test_wrong_prop_type(props):
    assert errors(doc_with(node("Label", "label1", props=props)))


def test_choice_out_of_range():
    d = doc_with()
    d.form.children[0].props["alignment"] = "middle"
    assert errors(d) == [("form.children[0].props.alignment", errors(d)[0][1])]


def test_newer_schema_version():
    d = doc_with()
    d.schema_version = 2
    assert "newer version" in errors(d)[0][1]


def test_root_must_be_form():
    d = doc_with()
    d.form.type = "Column"
    assert errors(d)


def test_invalid_handler_name():
    assert errors(doc_with(node("Button", "button1", events={"on_click": "not valid"})))


def test_unknown_type_prop_event_are_warnings():
    d = doc_with(node("Slider", "slider1", props={"x": 1}), node("Button", "button1", props={"color": "red"}, events={"on_hover": "h"}))
    assert errors(d) == []
    assert len([i for i in validate(d) if i.severity == "warning"]) == 3


def test_load_form_fixes_name_from_file(tmp_path: Path):
    path = tmp_path / "customer_form.pydeiform"
    save_form(doc_with(), path)
    doc, warnings = load_form(path)
    assert doc.form.name == "customer_form"
    assert any("customer_form" in w.message for w in warnings)


def test_load_form_raises_with_issues(tmp_path: Path):
    path = tmp_path / "main_window.pydeiform"
    save_form(doc_with(node("Label", "class")), path)
    with pytest.raises(FormError) as exc:
        load_form(path)
    assert exc.value.issues[0].path.endswith(".name")


def test_save_form_writes_lf_utf8(tmp_path: Path):
    path = tmp_path / "main_window.pydeiform"
    save_form(doc_with(), path)
    raw = path.read_bytes()
    assert b"\r\n" not in raw and not raw.startswith(b"\xef\xbb\xbf")
```

- [ ] **Passo 2: Rodar e ver falhar**

Run: `uv run pytest packages/pydei-core/tests/test_validation.py -v`
Esperado: FAIL com `ImportError`.

- [ ] **Passo 3: Implementar** `validation.py`, `load_form`/`save_form` e os reexports no `__init__.py`.

- [ ] **Passo 4: Rodar e ver passar**

Run: `uv run pytest packages/pydei-core -v`
Esperado: PASS.

- [ ] **Passo 5: Commit**

```bash
git add packages/pydei-core
git commit -m "feat(core): add form validation and file load/save"
```

---

### Tarefa 6: JSON Schema e cobertura total do Core

**Arquivos:**
- Criar: `packages/pydei-core/src/pydei/core/schema.py`, `packages/pydei-core/src/pydei/core/schema/pydeiform-1.schema.json`
- Teste: `packages/pydei-core/tests/test_schema.py`

**Interfaces:**
- Produz:
  - `build_json_schema() -> dict`: `FormDocument.model_json_schema()` acrescido de `"$schema": "https://json-schema.org/draft/2020-12/schema"` e `"title": "PyDEI form (schema version 1)"`.
  - `SCHEMA_PATH: Path` (o arquivo publicado).
  - Executar `python -m pydei.core.schema` regrava o arquivo publicado (`json.dumps(..., indent=2, sort_keys=True) + "\n"`).

- [ ] **Passo 1: Escrever os testes**

```python
import json

from pydei.core.schema import SCHEMA_PATH, build_json_schema


def test_published_schema_is_up_to_date():
    published = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    assert published == build_json_schema(), "run: uv run python -m pydei.core.schema"


def test_schema_describes_document():
    schema = build_json_schema()
    assert {"schema_version", "form"} <= set(schema["required"])
```

- [ ] **Passo 2: Rodar e ver falhar**

Run: `uv run pytest packages/pydei-core/tests/test_schema.py -v`
Esperado: FAIL.

- [ ] **Passo 3: Implementar `schema.py`, gerar o arquivo e incluir `schema/*.json` no wheel** (`[tool.hatch.build.targets.wheel] artifacts`, se necessário).

Run: `uv run python -m pydei.core.schema`

- [ ] **Passo 4: Verificar a cobertura total do Core**

Run: `uv run pytest packages/pydei-core --cov=pydei.core --cov-branch --cov-report=term-missing --cov-fail-under=100`
Esperado: PASS com 100%. Linhas sem cobertura recebem testes; não use `# pragma: no cover`, exceto no bloco `if __name__ == "__main__":`.

- [ ] **Passo 5: Commit**

```bash
git add packages/pydei-core
git commit -m "feat(core): publish pydeiform JSON Schema"
```

---

### Tarefa 7: Nomes e operações do designer

**Arquivos:**
- Criar: `packages/pydei-designer/src/pydei/designer/names.py`, `packages/pydei-designer/src/pydei/designer/ops.py`
- Teste: `packages/pydei-designer/tests/test_names.py`, `packages/pydei-designer/tests/test_ops.py`

**Interfaces:**
- Consome: `Node`, `FormDocument`, `get_spec`, `is_valid_name` (Core).
- Produz em `names.py`:
  - `is_valid_form_name(name: str) -> bool`: casa `^[a-z][a-z0-9_]*$` e `is_valid_name(name)`
  - `pascal_case(snake: str) -> str` (`"main_window"` → `"MainWindow"`)
  - `user_class_name(form_name: str) -> str` (`"MainWindow"`)
  - `ui_class_name(form_name: str) -> str` (`"MainWindowUI"`)
  - `next_component_name(doc: FormDocument, type_name: str) -> str`: `type_name.lower()` + o menor inteiro ≥ 1 ainda não usado
  - `default_handler_name(component_name: str, event: str) -> str` (`("button1", "on_click")` → `"on_button1_click"`)
- Produz em `ops.py` (todas geram `OperationError(ValueError)` com mensagem em inglês):
  - `find_node(doc, node_id: str) -> Node | None`
  - `find_parent(doc, node_id: str) -> tuple[Node, int] | None`
  - `add_component(doc, type_name: str, parent_id: str, index: int) -> Node`
  - `move_component(doc, node_id: str, new_parent_id: str, index: int) -> None`: `index` é a posição da faixa na lista **atual** de filhos do novo pai (antes de retirar o nó)
  - `remove_component(doc, node_id: str) -> None`
  - `set_prop(doc, node_id: str, name: str, value: object) -> None`: aceita o valor já tipado ou texto vindo do Inspector (`"12"` → `12` para int; `"1.5"` → `1.5` para float); `bool` só aceita `bool`; valida `choices`; propriedade inexistente no registro → erro
  - `rename_component(doc, node_id: str, new_name: str) -> None`
  - `set_event(doc, node_id: str, event: str, method_name: str) -> None`: `""` remove; evento inexistente → erro; nome inválido → erro

- [ ] **Passo 1: Escrever os testes**

```python
# test_names.py
from pydei.designer.names import (default_handler_name, is_valid_form_name, next_component_name,
                                  pascal_case, ui_class_name, user_class_name)


def test_class_names():
    assert pascal_case("main_window") == "MainWindow"
    assert user_class_name("customer_form2") == "CustomerForm2"
    assert ui_class_name("main_window") == "MainWindowUI"


def test_form_names():
    assert is_valid_form_name("main_window")
    assert not any(map(is_valid_form_name, ["MainWindow", "1form", "main-window", "class", "_x"]))


def test_handler_name():
    assert default_handler_name("button1", "on_click") == "on_button1_click"
    assert default_handler_name("text_field1", "on_submit") == "on_text_field1_submit"


def test_next_name_uses_smallest_free_number(make_doc):
    doc = make_doc(["button1", "button3"])  # fixture do conftest: Column com Buttons nomeados
    assert next_component_name(doc, "Button") == "button2"
    assert next_component_name(doc, "TextField") == "textfield1"
```

```python
# test_ops.py (com fixture make_doc em conftest.py montando Form > Column > componentes)
import pytest

from pydei.designer.ops import (OperationError, add_component, find_node, move_component,
                                remove_component, rename_component, set_event, set_prop)


def names(container):
    return [c.name for c in container.children]


def test_add_component_into_container(make_doc):
    doc = make_doc(["button1"])
    col = doc.form.children[0]
    new = add_component(doc, "Label", col.id, 0)
    assert names(col) == ["label1", "button1"] and new.props == {}


def test_add_into_non_container_fails(make_doc):
    doc = make_doc(["button1"])
    with pytest.raises(OperationError):
        add_component(doc, "Label", doc.form.children[0].children[0].id, 0)


@pytest.mark.parametrize("src,slot,expected", [
    (0, 3, ["b", "c", "a"]), (0, 2, ["b", "a", "c"]), (2, 0, ["c", "a", "b"]), (1, 1, ["a", "b", "c"]),
])
def test_reorder_uses_slot_of_current_list(make_doc, src, slot, expected):
    doc = make_doc(["a", "b", "c"])
    col = doc.form.children[0]
    move_component(doc, col.children[src].id, col.id, slot)
    assert names(col) == expected


def test_move_between_containers(make_doc):
    doc = make_doc(["a"])
    col = doc.form.children[0]
    row = add_component(doc, "Row", col.id, 1)
    move_component(doc, col.children[0].id, row.id, 0)
    assert names(col) == ["row1"] and names(row) == ["a"]


def test_move_into_own_descendant_fails(make_doc):
    doc = make_doc([])
    col = doc.form.children[0]
    row = add_component(doc, "Row", col.id, 0)
    with pytest.raises(OperationError):
        move_component(doc, col.id, row.id, 0)


def test_form_cannot_be_moved_or_removed(make_doc):
    doc = make_doc([])
    with pytest.raises(OperationError):
        remove_component(doc, doc.form.id)
    with pytest.raises(OperationError):
        move_component(doc, doc.form.id, doc.form.children[0].id, 0)


def test_remove_component(make_doc):
    doc = make_doc(["a", "b"])
    col = doc.form.children[0]
    remove_component(doc, col.children[0].id)
    assert names(col) == ["b"]


def test_set_prop_converts_inspector_text(make_doc):
    doc = make_doc(["a"])
    col = doc.form.children[0]
    set_prop(doc, col.id, "spacing", "24")
    assert col.props["spacing"] == 24


@pytest.mark.parametrize("name,value", [("spacing", "abc"), ("spacing", True), ("alignment", "middle"), ("nope", 1)])
def test_set_prop_rejects_invalid(make_doc, name, value):
    doc = make_doc([])
    with pytest.raises(OperationError):
        set_prop(doc, doc.form.children[0].id, name, value)


def test_rename_validates(make_doc):
    doc = make_doc(["a", "b"])
    col = doc.form.children[0]
    rename_component(doc, col.children[0].id, "title")
    assert col.children[0].name == "title"
    for bad in ["b", "class", "page"]:
        with pytest.raises(OperationError):
            rename_component(doc, col.children[0].id, bad)


def test_set_event(make_doc):
    doc = make_doc([])
    col = doc.form.children[0]
    btn = add_component(doc, "Button", col.id, 0)
    set_event(doc, btn.id, "on_click", "on_button1_click")
    assert btn.events == {"on_click": "on_button1_click"}
    set_event(doc, btn.id, "on_click", "")
    assert btn.events == {}
    with pytest.raises(OperationError):
        set_event(doc, btn.id, "on_hover", "x")


def test_unknown_id(make_doc):
    doc = make_doc([])
    assert find_node(doc, "missing") is None
    with pytest.raises(OperationError):
        remove_component(doc, "missing")
```

O fixture `make_doc(names: list[str]) -> FormDocument` fica em `packages/pydei-designer/tests/conftest.py` e cria `Form("main_window") > Column("column1") > Button(name)` para cada nome.

- [ ] **Passo 2: Rodar e ver falhar**

Run: `uv run pytest packages/pydei-designer -v`
Esperado: FAIL com `ModuleNotFoundError`.

- [ ] **Passo 3: Implementar `names.py` e `ops.py`** conforme as interfaces.

- [ ] **Passo 4: Rodar e ver passar**

Run: `uv run pytest packages/pydei-designer -v`
Esperado: PASS.

- [ ] **Passo 5: Commit**

```bash
git add packages/pydei-designer
git commit -m "feat(designer): add naming rules and form operations"
```

---

### Tarefa 8: Geração do `_ui.py`

**Arquivos:**
- Criar: `packages/pydei-designer/src/pydei/designer/codegen.py`
- Teste: `packages/pydei-designer/tests/test_codegen.py`, `packages/pydei-designer/tests/data/main_window_ui.expected.py`

**Interfaces:**
- Consome: `FormDocument`, `ui_class_name`.
- Produz:
  - `generate_ui_module(doc: FormDocument, form_name: str) -> str`
  - `ui_path(form_path: Path) -> Path` (`main_window.pydeiform` → `main_window_ui.py`)
  - `user_path(form_path: Path) -> Path` (`main_window.pydeiform` → `main_window.py`)
  - `write_ui_module(form_path: Path, doc: FormDocument) -> Path`: grava UTF-8, LF, e devolve o caminho

Saída exata, conforme a seção 6.2 da especificação. Atributos de todos os nós exceto o `Form`, em profundidade. Imports em ordem alfabética, só dos tipos usados. Tipo desconhecido é anotado como `Component` (importado de `pydei.runtime.components`). Formulário sem componentes: a classe tem apenas `__pydeiform__`.

- [ ] **Passo 1: Escrever o arquivo esperado e os testes**

`tests/data/main_window_ui.expected.py` contém exatamente o código da seção 6.2 da especificação para o documento `canonical.pydeiform` (column1, label1, button1). Copie `canonical.pydeiform` da Tarefa 4 para `packages/pydei-designer/tests/data/`.

```python
from pathlib import Path

from pydei.core import loads
from pydei.designer.codegen import generate_ui_module, ui_path, user_path, write_ui_module

DATA = Path(__file__).parent / "data"


def test_matches_expected_output():
    doc = loads((DATA / "canonical.pydeiform").read_text(encoding="utf-8"))
    expected = (DATA / "main_window_ui.expected.py").read_text(encoding="utf-8")
    assert generate_ui_module(doc, "main_window") == expected


def test_generated_code_compiles():
    doc = loads((DATA / "canonical.pydeiform").read_text(encoding="utf-8"))
    compile(generate_ui_module(doc, "main_window"), "main_window_ui.py", "exec")


def test_unknown_type_uses_component(make_doc):
    doc = make_doc(["a"])
    doc.form.children[0].children[0].type = "Slider"
    code = generate_ui_module(doc, "main_window")
    assert "    a: Component\n" in code and "Component" in code.splitlines()[2]


def test_paths(tmp_path):
    form = tmp_path / "main_window.pydeiform"
    assert ui_path(form).name == "main_window_ui.py"
    assert user_path(form).name == "main_window.py"


def test_write_is_deterministic(tmp_path, make_doc):
    form = tmp_path / "main_window.pydeiform"
    first = write_ui_module(form, make_doc(["a"])).read_bytes()
    assert write_ui_module(form, make_doc(["a"])).read_bytes() == first
    assert b"\r\n" not in first
```

- [ ] **Passo 2: Rodar e ver falhar**

Run: `uv run pytest packages/pydei-designer/tests/test_codegen.py -v`
Esperado: FAIL.

- [ ] **Passo 3: Implementar `codegen.py`.**

- [ ] **Passo 4: Rodar e ver passar**

Run: `uv run pytest packages/pydei-designer/tests/test_codegen.py -v`
Esperado: PASS.

- [ ] **Passo 5: Commit**

```bash
git add packages/pydei-designer
git commit -m "feat(designer): generate typed _ui.py module from form"
```

---

### Tarefa 9: Inserção de métodos de evento preservando o código

**Arquivos:**
- Criar: `packages/pydei-designer/src/pydei/designer/code.py`
- Teste: `packages/pydei-designer/tests/test_code.py`, `packages/pydei-designer/tests/data/code/*.py` (pares `<caso>.before.py` / `<caso>.after.py`)

**Interfaces:**
- Produz:
  - `CodeEditError(Exception)`
  - `ensure_method(path: Path, class_name: str, method_name: str, is_async: bool) -> bool`: `True` se inseriu, `False` se o método já existia

Algoritmo (seção 6.3 da especificação):

1. Ler os bytes; se o arquivo não existir → `CodeEditError(f"File not found: {path}")`. Decodificar UTF-8 (aceitar BOM e preservá-lo). Detectar a quebra de linha: CRLF se o texto contém `\r\n`, senão LF.
2. `module = parso.parse(text)`; procurar com `module.iter_classdefs()` a classe de nível superior `class_name`. Não encontrou → `CodeEditError(f"Class {class_name} not found in {path.name}")`.
3. Se algum `funcdef` direto no corpo da classe (inclusive `async def` e decorados) tiver o nome `method_name` → devolver `False`.
4. Indentação do método = a indentação da primeira instrução do corpo da classe (por exemplo, 4 espaços ou `\t`).
5. Ponto de inserção: logo após a última linha não vazia do corpo da classe (`classdef.end_pos`, descontando linhas em branco e comentários que pertencem ao que vem depois da classe).
6. Texto inserido: uma linha em branco, `{ind}{"async " if is_async else ""}def {method_name}(self, event):`, `{ind}{ind}pass`, usando a quebra de linha detectada. Se a última linha da classe não terminar com quebra de linha (fim de arquivo), adicionar uma antes.
7. Gravar com `newline=""`. Todo o conteúdo fora do trecho inserido permanece byte a byte igual.

Se a classe tem só `pass` como corpo, o `pass` é mantido. Removê-lo seria uma edição além do necessário.

- [ ] **Passo 1: Criar os pares de arquivos e o teste parametrizado**

Casos obrigatórios (cada um com `.before.py` e `.after.py`, `class MainWindow(MainWindowUI)` e inserção de `on_button1_click`):

| Caso | Conteúdo do `.before.py` |
|---|---|
| `basic` | classe com um método existente |
| `only_pass` | classe com corpo `pass` |
| `comments` | comentários dentro da classe, no fim do corpo e depois da classe |
| `trailing_blank` | três linhas em branco depois da classe |
| `decorators` | método decorado com `@staticmethod` no fim da classe |
| `nested_class` | classe aninhada `class Meta:` no fim do corpo |
| `docstring` | classe só com docstring |
| `tabs` | indentação com tab |
| `crlf` | arquivo inteiro com CRLF |
| `no_final_newline` | arquivo sem quebra de linha final |
| `other_classes` | uma classe antes e outra depois de `MainWindow` |
| `syntax_error_elsewhere` | função com erro de sintaxe **depois** da classe (Foco de revisão 4) |

```python
from pathlib import Path

import pytest

from pydei.designer.code import CodeEditError, ensure_method

CASES = Path(__file__).parent / "data" / "code"
NAMES = sorted(p.name.removesuffix(".before.py") for p in CASES.glob("*.before.py"))


@pytest.mark.parametrize("case", NAMES)
def test_inserts_method_preserving_everything_else(tmp_path, case):
    target = tmp_path / "main_window.py"
    target.write_bytes((CASES / f"{case}.before.py").read_bytes())
    assert ensure_method(target, "MainWindow", "on_button1_click", is_async=False) is True
    assert target.read_bytes() == (CASES / f"{case}.after.py").read_bytes()


def test_all_required_cases_exist():
    assert len(NAMES) == 12


def test_async_method(tmp_path):
    target = tmp_path / "main_window.py"
    target.write_text("class MainWindow:\n    pass\n", encoding="utf-8", newline="")
    ensure_method(target, "MainWindow", "on_save_click", is_async=True)
    assert "    async def on_save_click(self, event):\n        pass\n" in target.read_text(encoding="utf-8")


def test_existing_method_is_left_alone(tmp_path):
    target = tmp_path / "main_window.py"
    original = b"class MainWindow:\n    async def on_button1_click(self, e):\n        ...\n"
    target.write_bytes(original)
    assert ensure_method(target, "MainWindow", "on_button1_click", is_async=False) is False
    assert target.read_bytes() == original


def test_missing_class_leaves_file_untouched(tmp_path):
    target = tmp_path / "main_window.py"
    target.write_bytes(b"class Other:\n    pass\n")
    with pytest.raises(CodeEditError):
        ensure_method(target, "MainWindow", "on_x", is_async=False)
    assert target.read_bytes() == b"class Other:\n    pass\n"


def test_missing_file(tmp_path):  # Foco de revisão 5
    with pytest.raises(CodeEditError):
        ensure_method(tmp_path / "gone.py", "MainWindow", "on_x", is_async=False)
    assert not (tmp_path / "gone.py").exists()
```

- [ ] **Passo 2: Rodar e ver falhar**

Run: `uv run pytest packages/pydei-designer/tests/test_code.py -v`
Esperado: FAIL.

- [ ] **Passo 3: Implementar `ensure_method`** conforme o algoritmo.

Se a Tarefa 2 mostrou que o parso falha com sintaxe recente, aplique o plano B da seção 12 da especificação: localizar a classe e o fim do corpo com o `ast`, e inserir por texto.

- [ ] **Passo 4: Rodar e ver passar**

Run: `uv run pytest packages/pydei-designer/tests/test_code.py -v`
Esperado: PASS.

- [ ] **Passo 5: Commit**

```bash
git add packages/pydei-designer
git commit -m "feat(designer): insert event methods preserving user code"
```

---

### Tarefa 10: Projetos e formulários

**Arquivos:**
- Criar: `packages/pydei-designer/src/pydei/designer/project.py`
- Modificar: `packages/pydei-designer/src/pydei/designer/__init__.py` (reexportar a API pública)
- Teste: `packages/pydei-designer/tests/test_project.py`

**Interfaces:**
- Consome: `FormDocument`, `Node`, `save_form`, `is_valid_form_name`, `user_class_name`, `ui_class_name`, `write_ui_module`, `user_path`.
- Produz:
  - `Project(root: Path, name: str, main_form: Path)` (dataclass frozen; `main_form` é absoluto)
  - `ProjectError(Exception)`
  - `load_project(path: Path) -> Project | None`: `None` se não houver `pyproject.toml` com `[tool.pydei]`; lê com `tomllib`
  - `create_project(path: Path, name: str) -> Project`: cria a estrutura da seção 5.2 dos requisitos e o formulário `main_window`; a pasta deve estar vazia ou não existir (senão `ProjectError`); `name` deve casar `^[A-Za-z][A-Za-z0-9_-]*$`
  - `new_form_document(form_name: str) -> FormDocument`: `Form(name=form_name, props={"title": <form_name em Title Case com espaços>})` com um filho `Column("column1", props={"expand": True})`
  - `create_form(folder: Path, form_name: str) -> Path`: cria `.pydeiform`, `_ui.py` e `.py` (conteúdo da seção 6.4 da especificação) e devolve o caminho do `.pydeiform`; nome inválido ou arquivo já existente → `ProjectError`
  - `list_forms(project: Project) -> list[Path]`: todos os `*.pydeiform` dentro de `src/`, em ordem alfabética

Arquivos que `create_project` gera: `pyproject.toml` (seção 6.4 da especificação, com `name` do projeto), `.gitignore` (`.venv/`, `__pycache__/`, `dist/`, `build/`), `README.md` (`# <name>`), `src/main.py` (seção 6.4), `src/assets/.gitkeep`, `src/models/.gitkeep`, `src/services/.gitkeep`, `tests/.gitkeep`, mais `create_form(src/forms, "main_window")`.

O `uv.lock` não é criado pelo `create_project`: ele surge quando o usuário roda `uv sync`, e no Studio isso só acontece a partir da 0.2. Essa é uma decisão deste plano.

- [ ] **Passo 1: Escrever os testes**

```python
import subprocess
import sys
from pathlib import Path

import pytest

from pydei.core import load_form
from pydei.designer.project import ProjectError, create_form, create_project, list_forms, load_project


def test_create_and_load_project_with_spaces_and_accents(tmp_path):  # Foco de revisão 2
    root = tmp_path / "Meus Projetos" / "Cadastro Ação"
    project = create_project(root, "cadastro")
    assert load_project(root) == project
    assert project.main_form == root / "src" / "forms" / "main_window.pydeiform"
    for rel in ["pyproject.toml", ".gitignore", "README.md", "src/main.py", "src/assets",
                "src/forms/main_window.py", "src/forms/main_window_ui.py"]:
        assert (root / rel).exists(), rel


def test_new_form_is_valid_and_has_root_column(tmp_path):
    form = create_form(tmp_path, "customer_form")
    doc, warnings = load_form(form)
    assert warnings == []
    assert doc.form.props["title"] == "Customer Form"
    assert doc.form.children[0].type == "Column" and doc.form.children[0].props == {"expand": True}


def test_user_file_content(tmp_path):
    create_form(tmp_path, "customer_form")
    code = (tmp_path / "customer_form.py").read_text(encoding="utf-8")
    assert code == "from .customer_form_ui import CustomerFormUI\n\n\nclass CustomerForm(CustomerFormUI):\n    pass\n"


def test_generated_project_compiles(tmp_path):
    root = tmp_path / "app"
    create_project(root, "app")
    for py in root.rglob("*.py"):
        compile(py.read_text(encoding="utf-8"), str(py), "exec")


def test_errors(tmp_path):
    create_form(tmp_path, "main_window")
    with pytest.raises(ProjectError):
        create_form(tmp_path, "main_window")
    with pytest.raises(ProjectError):
        create_form(tmp_path, "MainWindow")
    with pytest.raises(ProjectError):
        create_project(tmp_path, "x")  # pasta não vazia


def test_load_project_without_tool_pydei(tmp_path):
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "x"\n', encoding="utf-8")
    assert load_project(tmp_path) is None
    assert load_project(tmp_path / "missing") is None


def test_list_forms(tmp_path):
    project = create_project(tmp_path / "app", "app")
    create_form(project.root / "src" / "forms", "about")
    assert [p.name for p in list_forms(project)] == ["about.pydeiform", "main_window.pydeiform"]
```

- [ ] **Passo 2: Rodar e ver falhar**

Run: `uv run pytest packages/pydei-designer/tests/test_project.py -v`
Esperado: FAIL.

- [ ] **Passo 3: Implementar `project.py` e os reexports em `pydei/designer/__init__.py`** (`ops`, `names`, `codegen`, `code`, `project`).

- [ ] **Passo 4: Verificar a cobertura total do Designer**

Run: `uv run pytest packages/pydei-designer --cov=pydei.designer --cov-branch --cov-report=term-missing --cov-fail-under=100`
Esperado: PASS com 100%.

- [ ] **Passo 5: Commit**

```bash
git add packages/pydei-designer
git commit -m "feat(designer): create and load projects and forms"
```

---

### Tarefa 11: Renderizador e componentes do Runtime

**Arquivos:**
- Criar: `packages/pydei-runtime/src/pydei/runtime/updates.py`, `renderer.py`, `components.py`
- Teste: `packages/pydei-runtime/tests/test_renderer.py`, `test_components.py`

**Interfaces:**
- Consome: `Node`, `get_spec`.
- Produz em `updates.py`:
  - `set_loop(loop: asyncio.AbstractEventLoop | None) -> None`
  - `request_update(control: ft.Control) -> None`: se o controle não está na página (`control.page` ausente ou acesso gera erro), não faz nada; se estiver na thread do loop, chama `control.update()`; senão, `loop.call_soon_threadsafe(control.update)`.
- Produz em `renderer.py`:
  - `build_control(node: Node, children: list[ft.Control]) -> ft.Control`: cria o controle Flet e aplica todas as propriedades (valor do documento ou padrão do registro)
  - `apply_prop(control: ft.Control, type_name: str, name: str, value: object) -> None`
  - `EVENT_ATTRS: dict[tuple[str, str], str]`: `("Button", "on_click") → "on_click"`, `("TextField", "on_change") → "on_change"`, `("TextField", "on_submit") → "on_submit"`

  Mapeamento para o Flet:

  | Tipo | Controle | Propriedades |
  |---|---|---|
  | `Form` | `ft.Column(controls=children, expand=True)` | `title`, `width`, `height` são aplicados na janela pelo `run()`, não no controle |
  | `Column` | `ft.Column` | `spacing`; `alignment` → `ft.MainAxisAlignment`; `horizontal_alignment` → `ft.CrossAxisAlignment`; `expand`; `scroll` → `ft.ScrollMode.AUTO` ou `None` |
  | `Row` | `ft.Row` | `spacing`; `alignment`; `vertical_alignment` → `ft.CrossAxisAlignment`; `expand`; `wrap` |
  | `Label` | `ft.Text` | `value`; `size`; `bold` → `weight=ft.FontWeight.BOLD` ou `None`; `expand` |
  | `Button` | `ft.Button` | `text` → `content`; `disabled`; `expand` |
  | `TextField` | `ft.TextField` | `value`; `label`; `hint` → `hint_text`; `password`; `disabled`; `expand` |
  | desconhecido | `ft.Container(content=ft.Text(f"<{type}>"), border=ft.Border.all(1, ft.Colors.GREY))` | — |

  Nomes do PyDEI para enums do Flet: `"space_between"` → `SPACE_BETWEEN` etc. (maiúsculas).
- Produz em `components.py`:
  - `Component`: `__init__(self, node: Node, control: ft.Control)`; atributos `name: str`, `type: str`, `control: ft.Control`. Ler uma propriedade do registro devolve o valor atual. Atribuir valida o tipo como em `set_prop`, aplica com `apply_prop` e chama `request_update(control)`. Atribuir nome que não é propriedade nem atributo próprio gera `AttributeError`.
  - Subclasses só com anotações tipadas, sem lógica: `Column`, `Row`, `Label`, `Button`, `TextField` (por exemplo, `class Label(Component): value: str; size: int; bold: bool; expand: bool`).
  - `COMPONENT_CLASSES: dict[str, type[Component]]`; tipo desconhecido usa `Component`.

- [ ] **Passo 1: Escrever os testes (sem abrir janela)**

```python
# test_renderer.py
import uuid

import flet as ft
import pytest

from pydei.core import Node
from pydei.runtime.renderer import build_control


def n(type_, **props):
    return Node(id=str(uuid.uuid4()), type=type_, name="x1", props=props)


def test_label():
    c = build_control(n("Label", value="Hi", bold=True), [])
    assert isinstance(c, ft.Text) and c.value == "Hi" and c.weight == ft.FontWeight.BOLD


def test_defaults_are_applied():
    c = build_control(n("Column"), [])
    assert c.spacing == 10 and c.alignment == ft.MainAxisAlignment.START


@pytest.mark.parametrize("value,expected", [("space_between", ft.MainAxisAlignment.SPACE_BETWEEN), ("center", ft.MainAxisAlignment.CENTER)])
def test_alignment_mapping(value, expected):
    assert build_control(n("Row", alignment=value), []).alignment == expected


def test_children_and_form():
    child = ft.Text("a")
    form = build_control(n("Form", title="T"), [child])
    assert isinstance(form, ft.Column) and form.controls == [child] and form.expand


def test_button_and_textfield():
    assert build_control(n("Button", text="Go"), []).content == "Go"
    tf = build_control(n("TextField", hint="name", password=True), [])
    assert tf.hint_text == "name" and tf.password


def test_unknown_type_placeholder():
    c = build_control(n("Slider"), [])
    assert isinstance(c, ft.Container) and "<Slider>" in c.content.value
```

```python
# test_components.py
import uuid

import pytest

from pydei.core import Node
from pydei.runtime.components import COMPONENT_CLASSES, Label
from pydei.runtime.renderer import build_control


def make_label():
    node = Node(id=str(uuid.uuid4()), type="Label", name="label1", props={"value": "a"})
    return Label(node, build_control(node, []))


def test_read_and_write_prop_updates_control():
    label = make_label()
    assert label.value == "a"
    label.value = "b"  # controle fora da página: request_update não faz nada
    assert label.control.value == "b"


def test_invalid_value_and_unknown_attr():
    label = make_label()
    with pytest.raises(TypeError):
        label.size = "big"
    with pytest.raises(AttributeError):
        label.colour = "red"


def test_classes():
    assert set(COMPONENT_CLASSES) == {"Column", "Row", "Label", "Button", "TextField"}
```

- [ ] **Passo 2: Rodar e ver falhar**

Run: `uv run pytest packages/pydei-runtime -v`
Esperado: FAIL.

- [ ] **Passo 3: Implementar `updates.py`, `renderer.py` e `components.py`.**

Confirme os nomes exatos de atributos e enums no Flet 1.1.4 (`ft.FontWeight.BOLD`, `ft.ScrollMode.AUTO`, `hint_text`, `wrap`) com `dataclasses.fields(ft.<Controle>)` antes de escrever. Ajuste os testes se o nome real for outro.

- [ ] **Passo 4: Rodar e ver passar**

Run: `uv run pytest packages/pydei-runtime -v`
Esperado: PASS.

- [ ] **Passo 5: Commit**

```bash
git add packages/pydei-runtime
git commit -m "feat(runtime): add Flet renderer and typed components"
```

---

### Tarefa 12: Form, eventos e `run()`

**Arquivos:**
- Criar: `packages/pydei-runtime/src/pydei/runtime/events.py`, `form.py`, `app.py`
- Modificar: `packages/pydei-runtime/src/pydei/runtime/__init__.py` (exportar `Form`, `Event`, `run`)
- Teste: `packages/pydei-runtime/tests/test_events.py`, `test_form.py`

**Interfaces:**
- Consome: `load_form`, `build_control`, `EVENT_ATTRS`, `COMPONENT_CLASSES`, `Component`, `set_loop`.
- Produz em `events.py`:
  - `Event(name: str, sender: Component | None, data: object | None)` (dataclass)
  - `async def dispatch(method: Callable, event: Event, on_error: Callable[[str, BaseException], None]) -> None`: `await method(event)` se for corrotina (`inspect.iscoroutinefunction`); senão `await asyncio.to_thread(method, event)`. Exceção → `on_error(method.__name__, exc)`, sem propagar.
  - `report_error(page: ft.Page | None) -> Callable[[str, BaseException], None]`: imprime o traceback completo em `sys.stderr` e, com página, mostra um `ft.SnackBar` com `f"Error in {name}: {exc}"`.
- Produz em `form.py`:
  - `Form`: `__init__(self)` carrega o `.pydeiform` (seção 7.2 da especificação), constrói a árvore com `build_control` (filhos primeiro), cria os componentes PyDEI, faz `setattr(self, node.name, component)` para cada nó exceto o `Form`, e liga os eventos de cada nó. Atributos: `components: dict[str, Component]`, `controls: list[ft.Control]` (o controle raiz do `Form`), `page: ft.Page | None` (atribuído pelo `run()`).
  - `Form.load_event() -> Event | None` e `Form.handler(name: str) -> Callable | None` (o método da instância com esse nome, ou `None` com aviso `warnings.warn`).
  - Ao ligar um evento: `setattr(control, EVENT_ATTRS[(type, event)], lambda e: dispatch(...))`, com o handler do Flet como `async`, criando `Event(name=event, sender=component, data=getattr(e, "data", None))`.
  - Localização do arquivo: o primeiro `cls` no MRO com `"__pydeiform__" in cls.__dict__`; caminho = `Path(inspect.getfile(cls)).with_name(cls.__pydeiform__)`.
- Produz em `app.py`:
  - `run(form_class: type[Form]) -> None`: `ft.run(main)` com `async def main(page)`, que chama `set_loop(asyncio.get_running_loop())`, instancia o formulário, define `page.title`, `page.window.width`, `page.window.height` a partir das props do `Form`, faz `page.add(*form.controls)`, atribui `form.page = page` e despacha `on_load`, se houver.

  Se a Tarefa 2 mostrou que `ft.run` não aceita função principal `async`, use a forma documentada pelo Flet 1.1.4 e ajuste aqui.

- [ ] **Passo 1: Escrever os testes**

Em `packages/pydei-runtime/tests/data/`: copie `canonical.pydeiform` com o nome `main_window.pydeiform` e copie o esperado da Tarefa 8 como `main_window_ui.py`.

```python
# test_events.py
import asyncio
import threading

from pydei.runtime.events import Event, dispatch


def test_sync_method_runs_in_worker_thread():
    seen = {}

    def handler(event):
        seen["thread"] = threading.get_ident()

    asyncio.run(dispatch(handler, Event("on_click", None, None), lambda *_: None))
    assert seen["thread"] != threading.get_ident()


def test_async_method_is_awaited():
    seen = []

    async def handler(event):
        await asyncio.sleep(0)
        seen.append(event.name)

    asyncio.run(dispatch(handler, Event("on_click", None, None), lambda *_: None))
    assert seen == ["on_click"]


def test_errors_are_reported_not_raised():
    reported = []

    def boom(event):
        raise ValueError("bad")

    async def aboom(event):
        raise KeyError("k")

    asyncio.run(dispatch(boom, Event("e", None, None), lambda n, ex: reported.append((n, type(ex)))))
    asyncio.run(dispatch(aboom, Event("e", None, None), lambda n, ex: reported.append((n, type(ex)))))
    assert reported == [("boom", ValueError), ("aboom", KeyError)]
```

```python
# test_form.py
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent / "data"))
from main_window_ui import MainWindowUI  # noqa: E402

from pydei.runtime.components import Button, Label  # noqa: E402


class MainWindow(MainWindowUI):
    def on_button1_click(self, event):
        self.label1.value = "clicked"


def test_components_are_attributes():
    form = MainWindow()
    assert isinstance(form.label1, Label) and isinstance(form.button1, Button)
    assert form.label1.value == "Hello"
    assert set(form.components) == {"column1", "label1", "button1"}


def test_event_is_bound_to_flet_control():
    form = MainWindow()
    assert form.button1.control.on_click is not None


def test_missing_handler_warns():
    class NoHandler(MainWindowUI):
        pass

    with pytest.warns(UserWarning, match="on_button1_click"):
        NoHandler()
```

- [ ] **Passo 2: Rodar e ver falhar**

Run: `uv run pytest packages/pydei-runtime -v`
Esperado: FAIL.

- [ ] **Passo 3: Implementar `events.py`, `form.py`, `app.py`** e os exports.

- [ ] **Passo 4: Rodar e ver passar**

Run: `uv run pytest packages/pydei-runtime -v`
Esperado: PASS.

- [ ] **Passo 5: Verificar de ponta a ponta com um projeto gerado**

```bash
uv run python -c "from pathlib import Path; from pydei.designer import create_project; create_project(Path('spikes/e2e'), 'e2e')"
uv run python spikes/e2e/src/main.py
```

Esperado: abre uma janela "Main Window" vazia, sem erros no terminal. Feche-a.

- [ ] **Passo 6: Commit**

```bash
git add packages/pydei-runtime
git commit -m "feat(runtime): add Form base class, sync/async event dispatch and run()"
```

---

### Tarefa 13: Studio: estado, execução e janela

**Arquivos:**
- Criar: `packages/pydei-studio/src/pydei/studio/strings.py`, `state.py`, `runner.py`, `window.py`, `__main__.py`
- Teste: `packages/pydei-studio/tests/test_state.py`, `test_runner.py`

**Interfaces:**
- Consome: `Project`, `load_project`, `create_project`, `create_form`, `list_forms`, `load_form`, `save_form`, `write_ui_module`, `ensure_method`, `user_path`, `user_class_name`, funções de `ops`.
- Produz em `strings.py`: `TEXT: dict[str, str]`, com chaves como `"new_form"`, `"open_form"`, `"save"`, `"run"`, `"stop"`, `"palette"`, `"tree"`, `"properties"`, `"events"`, `"create"`, `"unsaved_changes"`, `"create_project_prompt"`, `"sync"`, `"async"`. Valores em inglês.
- Produz em `state.py` (sem Flet):
  - `StudioState(project: Project)`, com os atributos `form_path: Path | None`, `doc: FormDocument | None`, `selected_id: str | None`, `dirty: bool`, `listeners: list[Callable[[], None]]`
  - `open_form(path: Path) -> list[Issue]` (avisos); `save() -> None` (salva o `.pydeiform` e regenera o `_ui.py`; `dirty = False`); `new_form(name: str) -> Path` (`create_form` em `project.root / "src" / "forms"`, depois `open_form`)
  - `apply(op: Callable[..., object], *args) -> object`: executa a operação de `ops` sobre `self.doc`, marca `dirty = True` e notifica os listeners; `OperationError` propaga sem alterar `dirty`
  - `select(node_id: str | None) -> None`: notifica os listeners
  - `create_event_handler(node_id: str, event: str, is_async: bool) -> str`: nome padrão → `set_event` → `save()` → `ensure_method(user_path(form_path), user_class_name(form_name), name, is_async)`; devolve o nome. `CodeEditError` propaga, e o documento já salvo mantém a associação.
- Produz em `runner.py` (sem Flet):
  - `AppRunner(project_root: Path)`, com `start() -> None` (`subprocess.Popen([sys.executable, "src/main.py"], cwd=project_root)`, sempre com lista de argumentos, nunca uma string de shell), `stop() -> None` (`terminate()` seguido de `wait(timeout=5)`; se expirar, `kill()`) e `is_running() -> bool`
- Produz em `window.py`: `async def studio_main(page: ft.Page, project_path: Path) -> None`. Se `load_project(project_path)` devolver `None`, mostra primeiro um diálogo `TEXT["create_project_prompt"]` e, se confirmado, chama `create_project(project_path, project_path.name)`; se recusado, fecha a janela. Depois monta a janela da seção 8.2 da especificação. Barra de ferramentas: New Form (diálogo com o nome), Open Form (menu com `list_forms`), Save (botão e Ctrl+S), Run (salva e chama `runner.start()`), Stop. Título: `"PyDEI Studio — <form> *"` (asterisco quando `dirty`). Ao trocar de formulário ou fechar com alterações pendentes, pergunta antes. Os três painéis (`design_area`, `tree`, `inspector`) entram nas Tarefas 14 e 15; nesta tarefa, use contêineres vazios no lugar deles.
- Produz em `__main__.py`: `main() -> None`, que lê o caminho em `sys.argv[1]` (padrão: diretório atual), converte com `Path(...).resolve()` e chama `ft.run` com uma função principal que delega para `studio_main(page, path)`.

- [ ] **Passo 1: Escrever os testes**

```python
# test_state.py
from pathlib import Path

import pytest

from pydei.designer import create_project, ops
from pydei.studio.state import StudioState


@pytest.fixture
def state(tmp_path):
    project = create_project(tmp_path / "Meu App", "app")  # Foco de revisão 2
    s = StudioState(project)
    s.open_form(project.main_form)
    return s


def test_apply_marks_dirty_and_notifies(state):
    calls = []
    state.listeners.append(lambda: calls.append(1))
    col = state.doc.form.children[0]
    state.apply(ops.add_component, "Button", col.id, 0)
    assert state.dirty and calls


def test_failed_operation_keeps_state(state):
    with pytest.raises(ops.OperationError):
        state.apply(ops.remove_component, state.doc.form.id)
    assert not state.dirty


def test_save_writes_form_and_ui(state):
    col = state.doc.form.children[0]
    state.apply(ops.add_component, "Label", col.id, 0)
    state.save()
    assert not state.dirty
    assert "label1: Label" in state.form_path.with_name("main_window_ui.py").read_text(encoding="utf-8")


def test_create_event_handler(state):
    col = state.doc.form.children[0]
    btn = state.apply(ops.add_component, "Button", col.id, 0)
    name = state.create_event_handler(btn.id, "on_click", is_async=True)
    assert name == "on_button1_click"
    code = state.form_path.with_name("main_window.py").read_text(encoding="utf-8")
    assert "async def on_button1_click(self, event):" in code


def test_new_form(state):
    path = state.new_form("about")
    assert path.name == "about.pydeiform" and state.form_path == path
```

```python
# test_runner.py
import sys
import time

from pydei.studio.runner import AppRunner


def test_start_and_stop(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text("import time\ntime.sleep(30)\n", encoding="utf-8")
    runner = AppRunner(tmp_path)
    runner.start()
    assert runner.is_running()
    runner.stop()
    time.sleep(0.2)
    assert not runner.is_running()
```

- [ ] **Passo 2: Rodar e ver falhar**

Run: `uv run pytest packages/pydei-studio -v`
Esperado: FAIL.

- [ ] **Passo 3: Implementar `strings.py`, `state.py`, `runner.py`, `window.py`, `__main__.py`.**

- [ ] **Passo 4: Rodar os testes e abrir o Studio**

Run: `uv run pytest packages/pydei-studio -v`
Esperado: PASS.

Run: `uv run pydei-studio "spikes/Studio Teste"`
Esperado: diálogo oferecendo criar o projeto; depois, a janela com a barra de ferramentas. New Form cria e abre `about`; Run abre a janela do app; Stop a fecha.

- [ ] **Passo 5: Commit**

```bash
git add packages/pydei-studio
git commit -m "feat(studio): add studio state, app runner and main window"
```

---

### Tarefa 14: Studio: área de design

**Arquivos:**
- Criar: `packages/pydei-studio/src/pydei/studio/design_area.py`
- Modificar: `packages/pydei-studio/src/pydei/studio/window.py` (trocar o contêiner vazio pela área de design e incluir a paleta)

**Interfaces:**
- Consome: `StudioState`, `build_control`, `REGISTRY`, `ops.add_component`, `ops.move_component`, `ops.remove_component`, o resultado da Tarefa 2 (como identificar o `Draggable` solto).
- Produz:
  - `build_palette(state: StudioState) -> ft.Control`: um `ft.Draggable(group="component", data=f"new:{type}")` por tipo do registro exceto `Form`, agrupados por `category`
  - `build_design_area(state: StudioState) -> ft.Control`: reconstrói a partir de `state.doc` sempre que um listener é notificado

Montagem recursiva de um nó (seção 8.3 da especificação):

1. Para containers, a lista de filhos montada é `[slot(0), wrap(filho0), slot(1), wrap(filho1), …, slot(n)]`. Para os demais, `[]`.
2. `control = build_control(node, filhos_montados)`; desligar a interação real (`ft.Container(ignore_interactions=True)` em volta dos controles que não são containers).
3. `wrap(node)` = `ft.Draggable(group="component", data=f"move:{node.id}", content=ft.GestureDetector(on_tap=select, content=ft.Container(border=<azul se selecionado, senão transparente>, content=control)))`. O `Form` não é arrastável.
4. `slot(i)` = `ft.DragTarget(group="component", content=ft.Container(height=8), on_will_accept=<destacar>, on_leave=<apagar destaque>, on_accept=<soltar>)`. Ao soltar: `new:<type>` → `state.apply(ops.add_component, type, parent.id, i)` e seleciona o novo nó; `move:<id>` → `state.apply(ops.move_component, id, parent.id, i)`. `OperationError` vira um `ft.SnackBar` com a mensagem.
5. Tecla Delete (`page.on_keyboard_event`) com seleção que não é o `Form` → `state.apply(ops.remove_component, selected_id)`.

Se a Tarefa 2 mostrou que arrastar e soltar aninhado não funciona, aplique o plano B da seção 12 da especificação: arrastar apenas da paleta, e botões "Move up", "Move down" e "Move to…" no Inspector para reordenar e mover.

- [ ] **Passo 1: Implementar `build_palette` e `build_design_area` e ligar ambos na janela.**

- [ ] **Passo 2: Verificar manualmente**

Run: `uv run pydei-studio "spikes/Studio Teste"`

Esperado:

- arrastar Button da paleta para a faixa dentro de `column1` adiciona `button1`;
- arrastar Row para a coluna e depois um Label para dentro da Row funciona;
- arrastar `button1` para outra faixa reordena; para dentro da Row, move;
- a faixa sob o cursor fica destacada;
- clicar seleciona (borda azul), e o botão desenhado não dispara nada;
- Delete remove o selecionado; com o `Form` selecionado, nada acontece;
- tentar soltar uma Row dentro dela mesma mostra uma mensagem de erro, sem travar.

- [ ] **Passo 3: Rodar a suíte inteira**

Run: `uv run pytest -v`
Esperado: PASS.

- [ ] **Passo 4: Commit**

```bash
git add packages/pydei-studio
git commit -m "feat(studio): add design area with palette, drop slots and selection"
```

---

### Tarefa 15: Studio: árvore e Object Inspector

**Arquivos:**
- Criar: `packages/pydei-studio/src/pydei/studio/tree.py`, `inspector.py`
- Modificar: `packages/pydei-studio/src/pydei/studio/window.py`

**Interfaces:**
- Consome: `StudioState`, `get_spec`, `ops.set_prop`, `ops.rename_component`, `default_handler_name`, `StudioState.create_event_handler`.
- Produz:
  - `build_tree(state: StudioState) -> ft.Control`: uma linha por nó (`f"{name} : {type}"`), com indentação de 16 px por nível; a linha selecionada fica destacada; clicar → `state.select(id)`
  - `build_inspector(state: StudioState) -> ft.Control`: abas **Properties** e **Events** para o nó selecionado (seção 8.5 da especificação)

Editores por `PropSpec`: `str` → `ft.TextField`; `int` e `float` → `ft.TextField`, aplicados ao confirmar (`on_submit` ou `on_blur`); `bool` → `ft.Checkbox`; `choices` → `ft.Dropdown`. Erro de `OperationError` → `error_text` no próprio campo, sem alterar o documento. Campo `name` → `ops.rename_component`.

Aba Events: para cada evento do `ComponentSpec`, mostra o método associado (ou vazio) e um botão Create. Create abre um diálogo com o nome sugerido (`default_handler_name`, editável) e a escolha sync/async, e chama `state.create_event_handler`. `CodeEditError` vira um diálogo com a mensagem.

- [ ] **Passo 1: Implementar `build_tree` e `build_inspector` e ligar ambos na janela.**

- [ ] **Passo 2: Verificar manualmente**

Run: `uv run pydei-studio "spikes/Studio Teste"`

Esperado:

- a árvore acompanha cada adição, movimento e remoção; clicar seleciona na área de design e no Inspector;
- alterar `text` de um Button atualiza o desenho;
- `spacing` com `abc` mostra erro no campo e não muda nada;
- renomear para `page` ou para um nome já usado mostra erro;
- Create em `on_click` com async insere `async def on_button1_click(self, event):` em `main_window.py`, sem alterar o resto do arquivo (confira com `git diff --no-index`, ou abrindo o arquivo antes e depois).

- [ ] **Passo 3: Rodar a suíte inteira**

Run: `uv run pytest -v`
Esperado: PASS.

- [ ] **Passo 4: Commit**

```bash
git add packages/pydei-studio
git commit -m "feat(studio): add component tree and object inspector"
```

---

### Tarefa 16: Aceitação

**Arquivos:**
- Criar: `examples/hello/` (gerado pelo Studio), `docs/desenvolvimento/aceitacao-0.1.md`

- [ ] **Passo 1: Montar `examples/hello` pelo Studio**

Run: `uv run pydei-studio examples/hello`

Pelo Studio, sem editar o JSON:

1. Dentro de `column1`: um `TextField` (`text_field1`), uma `Row` com `wrap` ligado contendo os botões `sync_button` (texto "Sync 3s") e `async_button` (texto "Async 3s"), e um `Label` `status`.
2. Crie `on_sync_button_click` (sync) e `on_async_button_click` (async).

No `main_window.py`, edite à mão:

```python
import asyncio
import time

# ... dentro da classe:
    def on_sync_button_click(self, event):
        self.status.value = "sync working..."
        time.sleep(3)
        self.status.value = "sync done"

    async def on_async_button_click(self, event):
        self.status.value = "async working..."
        await asyncio.sleep(3)
        self.status.value = "async done"
```

Acrescente um comentário à mão em `main_window.py` e depois crie mais um evento pelo Studio (`on_change` do `text_field1`).

- [ ] **Passo 2: Executar o roteiro da seção 10 da especificação**

Para cada critério de 1 a 10, registre em `docs/desenvolvimento/aceitacao-0.1.md`: o critério, como foi verificado e o resultado (passou/falhou, com observações). Pontos de atenção:

- **Critério 5:** durante os 3 s de cada botão, o `text_field1` continua aceitando digitação.
- **Critério 7:** o comentário manual e os métodos editados continuam intactos depois do segundo evento criado.
- **Critério 9:** ao estreitar a janela, os botões da Row quebram de linha.
- **RF-021:** `cd examples/hello && uv run python src/main.py` executa o app fora do Studio.

- [ ] **Passo 3: Rodar a suíte completa com cobertura**

```bash
uv run pytest -v
uv run pytest packages/pydei-core packages/pydei-designer --cov=pydei.core --cov=pydei.designer --cov-branch --cov-fail-under=100
uv run ruff check . && uv run ruff format --check .
uv run --python 3.12 pytest
uv run --python 3.14 pytest
```

Esperado: tudo passa.

- [ ] **Passo 4: Commit**

```bash
git add examples docs/desenvolvimento/aceitacao-0.1.md
git commit -m "test: add hello example and 0.1 acceptance report"
```

---

## Cobertura da especificação

| Seção da especificação | Tarefa |
|---|---|
| 3. Arquitetura, pacotes e ferramentas | 1 |
| 4.1–4.3 Formato e serialização | 4 |
| 4.4 Validação | 5 |
| 4.5 JSON Schema | 6 |
| 5. Registro de componentes | 3 |
| 6.1 Operações | 7 |
| 6.2 `_ui.py` | 8 |
| 6.3 Edição de código | 9 |
| 6.4 Projetos e formulários | 10 |
| 7.1 Componentes PyDEI | 11 |
| 7.2–7.4 Form, run, eventos | 12 |
| 8.1, 8.2, 8.6, 8.7 Studio: abertura, janela, salvar, executar | 13 |
| 8.3 Área de design | 14 |
| 8.4, 8.5 Árvore e Inspector | 15 |
| 9. Testes | 1, 6, 10, 16 |
| 10. Aceitação | 16 |
| 12. Riscos | 2 |
