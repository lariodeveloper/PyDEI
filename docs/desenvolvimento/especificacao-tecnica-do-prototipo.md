# PyDEI
## Especificação Técnica do Protótipo (versão 0.1)

**Versão do documento:** 1.0  
**Status:** Proposta para revisão  
**Base:** [Requisitos do Projeto](requisitos-do-projeto.md), versão 1.5 (seções 20 e 21.8)  
**Plataforma do protótipo:** Windows

---

# 1. Objetivo

Este documento define **como** a versão 0.1 do PyDEI será construída. O **quê** e o **porquê** estão no documento de requisitos.

A versão 0.1 é o protótipo da seção 20 dos requisitos. Ela deve provar que:

1. É possível desenhar um formulário visualmente, salvá-lo em `.pydeiform` e executá-lo.
2. O Core funciona sem o Flet.
3. A lógica em Python fica separada do formulário e nunca é danificada pela IDE.
4. Eventos síncronos e assíncronos funcionam sem congelar a interface.

O protótipo é a fundação das versões seguintes. Não é descartável: o código do Core, do Runtime e do Designer deve ter qualidade de produção. A interface do Studio pode ser simples.

---

# 2. Escopo

## 2.1. Dentro do escopo

| Item | Requisitos relacionados |
|---|---|
| Repositório, workspace, licenças, testes e lint | Fase de fundação (21.8) |
| Modelo do formulário, registro de componentes, validação, serialização e JSON Schema | RF-012, RF-027, RNF-015 |
| Componentes: Form, Column, Row, Label, Button, TextField | RF-011 (parcial) |
| Operações do designer: adicionar, mover, reordenar, remover, editar propriedades, renomear | RF-004, RF-005, RF-007 |
| Geração do `_ui.py` | RF-025 (parcial: ao salvar) |
| Criação de métodos de evento preservando formatação | RF-013, RF-014 |
| Runtime em Flet com eventos síncronos e assíncronos | RF-013, RF-021 |
| Studio mínimo: paleta, área de design, árvore, Object Inspector, salvar, abrir, novo formulário, executar | RF-004 a RF-007 |
| Criação de projeto a partir do template "Desktop App" | RF-001 (parcial), RF-026 |

## 2.2. Fora do escopo

| Item | Versão prevista |
|---|---|
| Editor de código, language server e console | 0.2 |
| Debugger | 0.3 |
| Undo/redo, copy/paste, preview em tamanhos de janela | 0.4 |
| Demais componentes da versão 1.0 | 0.4 |
| Modo de confiança do projeto | 0.4 ou antes, quando o Studio abrir projetos de terceiros |
| CLI e build de instalador | 0.5 |
| Interpretador Python próprio do projeto (o protótipo usa o interpretador do Studio) | Feito na 0.2: `.venv` por projeto (`specs/2026-12-08-project-env-design.md`) |
| Renomear componente atualizando o código do usuário | Pós-0.1 |
| Tema visual do Studio próximo ao Visual Studio | Pós-0.1 |

---

# 3. Arquitetura

## 3.1. Pacotes

O repositório será um workspace do `uv` com quatro pacotes na versão 0.1:

| Pacote | Módulo Python | Licença | Depende de | Responsabilidade |
|---|---|---|---|---|
| `pydei-core` | `pydei.core` | MIT-0 | nenhuma | Modelo do formulário, registro de componentes, validação, serialização, JSON Schema. Sem nenhum framework de interface. |
| `pydei-runtime` | `pydei.runtime` | MIT-0 | `pydei-core`, `flet` | Componentes PyDEI, renderizador Flet, classe base `Form`, despacho de eventos, função `run()`. |
| `pydei-designer` | `pydei.designer` | MIT | `pydei-core`, `parso` | Lógica do designer sem interface: operações no formulário, nomes, geração do `_ui.py`, edição de código, criação de projetos e formulários. |
| `pydei-studio` | `pydei.studio` | MIT | `pydei-designer`, `pydei-runtime`, `flet` | Interface do Studio em Flet. |

Dependências entre pacotes:

```text
pydei-studio ──► pydei-designer ──► pydei-core
      │                                 ▲
      └────────► pydei-runtime ─────────┘
```

Regras:

- `pydei.core` não pode importar `flet` nem qualquer framework de interface (seção 4.5 dos requisitos).
- `pydei.designer` não pode importar `flet`. Toda lógica do designer deve ser testável sem abrir janelas.
- `pydei.runtime` e `pydei.core` são distribuídos com as aplicações e, por isso, são MIT-0 (seção 2.1 dos requisitos).
- A CLI da versão 0.5 dependerá de `pydei-designer`, reaproveitando a geração do `_ui.py` e a criação de projetos.

## 3.2. Diferenças em relação à seção 18 dos requisitos

A seção 18 prevê os pacotes `pydei-components` e `pydei-renderer-flet` separados. Na versão 0.1:

- Os componentes e o renderizador Flet ficam dentro de `pydei-runtime`, porque existe um único renderizador. A separação será feita quando surgir um segundo renderizador ou componentes de terceiros.
- `pydei-sdk` e `pydei-cli` ainda não existem.

## 3.3. Estrutura do repositório

```text
PyDEI/
├── pyproject.toml                 # raiz do workspace uv; ferramentas de desenvolvimento
├── uv.lock
├── .gitignore
├── LICENSE                        # MIT (texto geral do repositório)
├── THIRD_PARTY_LICENSES.md
├── README.md
├── mkdocs.yml                     # site de documentação (MkDocs + Material)
├── docs/                          # fontes do site; docs/desenvolvimento/ = planejamento
├── packages/
│   ├── pydei-core/
│   │   ├── pyproject.toml
│   │   ├── LICENSE                # MIT-0
│   │   ├── src/pydei/core/
│   │   └── tests/
│   ├── pydei-runtime/             # mesma estrutura; LICENSE MIT-0
│   ├── pydei-designer/            # mesma estrutura; LICENSE MIT
│   └── pydei-studio/              # mesma estrutura; LICENSE MIT
├── examples/
│   └── hello/                     # projeto de exemplo usado na aceitação
└── docs/
```

`pydei` é um namespace package implícito: não existe `pydei/__init__.py` em nenhum pacote. Cada pacote fornece apenas o seu subpacote (`pydei/core/`, `pydei/runtime/` etc.).

## 3.4. Ferramentas

| Item | Escolha |
|---|---|
| Python | `requires-python = ">=3.12"` em todos os pacotes. Desenvolvimento e testes em 3.12 e 3.14. |
| Workspace e dependências | `uv` |
| Build backend dos pacotes | `hatchling` |
| Testes | `pytest`, `pytest-cov` |
| Lint e formatação | `ruff` |
| Flet | Versão fixada (`flet==1.1.4` e `flet-desktop==1.1.4` no momento da escrita) |
| parso | Versão fixada |

---

# 4. Formato `.pydeiform` (versão de esquema 1)

## 4.1. Exemplo

```json
{
  "schema_version": 1,
  "form": {
    "id": "8f0c1b2e-6a3d-4c1e-9b7a-2d5e4f6a7b8c",
    "type": "Form",
    "name": "main_window",
    "props": {
      "title": "Main Window"
    },
    "events": {},
    "children": [
      {
        "id": "1a2b3c4d-0000-4000-8000-000000000001",
        "type": "Column",
        "name": "column1",
        "props": {
          "expand": true,
          "spacing": 20
        },
        "events": {},
        "children": [
          {
            "id": "1a2b3c4d-0000-4000-8000-000000000002",
            "type": "Label",
            "name": "label1",
            "props": {
              "value": "Hello"
            },
            "events": {},
            "children": []
          },
          {
            "id": "1a2b3c4d-0000-4000-8000-000000000003",
            "type": "Button",
            "name": "button1",
            "props": {
              "text": "Click me"
            },
            "events": {
              "on_click": "on_button1_click"
            },
            "children": []
          }
        ]
      }
    ]
  },
  "metadata": {
    "created_with": "pydei 0.1.0"
  }
}
```

## 4.2. Estrutura

**Documento:**

| Campo | Tipo | Descrição |
|---|---|---|
| `schema_version` | inteiro | Versão do esquema. Na 0.1, sempre `1`. |
| `form` | nó | Nó raiz, obrigatoriamente do tipo `Form`. |
| `metadata` | objeto | Informações livres. O PyDEI preserva o que não reconhece. |

**Nó (componente):**

| Campo | Tipo | Descrição |
|---|---|---|
| `id` | UUID (texto) | Identificador estável. Nunca muda, mesmo ao renomear. |
| `type` | texto | Tipo do componente, conforme o registro (seção 5). |
| `name` | texto | Nome do componente. Vira atributo Python: deve ser um identificador válido, não pode ser palavra reservada nem começar com `_` ou `on_`, não pode ser um nome usado pela classe `Form` (`components`, `controls`, `handler`, `load_event`, `page`) e deve ser único no formulário. |
| `props` | objeto | Propriedades. Só aparecem as que diferem do valor padrão. |
| `events` | objeto | Evento → nome do método Python. |
| `children` | lista de nós | Filhos, em ordem. Só containers podem ter filhos. |

Regras:

- O layout é representado pela hierarquia de containers e por propriedades (seção 9 dos requisitos). Não há coordenadas na versão 0.1, porque o container `Canvas` está fora do escopo.
- O nome do formulário é o nome base do arquivo (`main_window.pydeiform` → `main_window`). Se o campo `form.name` divergir (por exemplo, após renomear o arquivo fora do Studio), vale o nome do arquivo: o Core emite um aviso e corrige o campo no próximo salvamento.

## 4.3. Serialização determinística

O mesmo formulário deve sempre gerar exatamente os mesmos bytes:

- JSON com indentação de 2 espaços, UTF-8 sem BOM, sem escapar caracteres não ASCII.
- Quebras de linha LF e uma quebra de linha no fim do arquivo.
- Campos do documento e dos nós sempre na ordem das tabelas acima.
- Chaves de `props`, `events` e `metadata` em ordem alfabética.
- Campos desconhecidos (de versões futuras ou de ferramentas externas) são preservados e gravados depois dos campos conhecidos, em ordem alfabética.
- Propriedades com valor igual ao padrão não são gravadas.

## 4.4. Validação

Ao abrir um arquivo, o Core deve informar erros com o caminho do nó (por exemplo, `form.children[0].children[1].name`):

| Situação | Tratamento |
|---|---|
| JSON inválido | Erro. O arquivo não abre. |
| `schema_version` maior que a suportada | Erro com mensagem clara ("criado por versão mais nova do PyDEI"). |
| Nome inválido, repetido ou palavra reservada | Erro. |
| Filhos em componente que não é container | Erro. |
| Propriedade com tipo errado | Erro. |
| Tipo de componente desconhecido | Aviso. O nó é preservado e exibido no designer como uma caixa genérica com o nome do tipo. |
| Propriedade ou evento desconhecido | Aviso. O valor é preservado. |

## 4.5. JSON Schema

O JSON Schema fica em `packages/pydei-core/src/pydei/core/schema/pydeiform-1.schema.json` e é escrito à mão. Um teste garante que ele tem os mesmos campos do modelo do Core.

---

# 5. Registro de componentes (Core)

## 5.1. Descrição de um componente

Cada componente é descrito por dados, sem código de interface:

```python
@dataclass(frozen=True)
class PropSpec:
    name: str
    type: type          # str, int, float, bool
    default: object
    choices: tuple[str, ...] | None = None   # para propriedades de lista fixa
    category: str = "General"                # grupo no Object Inspector

@dataclass(frozen=True)
class ComponentSpec:
    type: str
    category: str
    is_container: bool
    props: tuple[PropSpec, ...]
    events: tuple[str, ...]
```

O registro é um dicionário `type → ComponentSpec`, interno na versão 0.1 (o registro público fica para o SDK, após a 1.0).

## 5.2. Componentes da versão 0.1

| Tipo | Categoria | Container | Propriedades | Eventos |
|---|---|---|---|---|
| `Form` | Containers | Sim | `title` (str), `width` (int, 800), `height` (int, 600) | `on_load` |
| `Column` | Layouts | Sim | `spacing` (int, 10), `alignment` (lista), `horizontal_alignment` (lista), `expand` (bool), `scroll` (bool) | — |
| `Row` | Layouts | Sim | `spacing` (int, 10), `alignment` (lista), `vertical_alignment` (lista), `expand` (bool), `wrap` (bool) | — |
| `Label` | Basic Controls | Não | `value` (str), `size` (int), `bold` (bool), `expand` (bool) | — |
| `Button` | Basic Controls | Não | `text` (str), `disabled` (bool), `expand` (bool) | `on_click` |
| `TextField` | Basic Controls | Não | `value` (str), `label` (str), `hint` (str), `password` (bool), `disabled` (bool), `expand` (bool) | `on_change`, `on_submit` |

Os valores de `alignment` e similares usam nomes próprios do PyDEI (`start`, `center`, `end`, `space_between`, `space_around`, `space_evenly`), traduzidos para o Flet pelo renderizador.

---

# 6. Designer (lógica, sem interface)

## 6.1. Operações sobre o formulário

Funções puras em `pydei.designer.ops`, que recebem o documento e devolvem o resultado ou um erro claro:

| Operação | Regras |
|---|---|
| `add_component(doc, type, parent_id, index)` | O pai deve ser container. Gera UUID e nome automático (`button1`, `button2`…), o menor número livre. |
| `move_component(doc, id, new_parent_id, index)` | Serve para reordenar e para mover entre containers. Proibido mover para dentro de si mesmo ou de um descendente. O `Form` não pode ser movido. |
| `remove_component(doc, id)` | Remove o nó e seus filhos. O `Form` não pode ser removido. |
| `set_prop(doc, id, name, value)` | Converte e valida o valor conforme o `PropSpec`. Valor igual ao padrão remove a chave. |
| `rename_component(doc, id, new_name)` | Valida o nome. Na 0.1, não altera o código do usuário. |
| `set_event(doc, id, event, method_name)` | O método deve ser um identificador válido. Valor vazio remove a associação. |

Nome padrão de método de evento: `on_<nome do componente>_<evento sem o prefixo on_>`. Exemplo: `button1` + `on_click` → `on_button1_click`.

## 6.2. Geração do `_ui.py`

Para `main_window.pydeiform`, o designer gera `main_window_ui.py`:

```python
# Generated by PyDEI from main_window.pydeiform. Do not edit.
from pydei.runtime import Form
from pydei.runtime.components import Button, Column, Label


class MainWindowUI(Form):
    __pydeiform__ = "main_window.pydeiform"

    column1: Column
    label1: Label
    button1: Button
```

Regras:

- Classe do usuário: nome do arquivo em PascalCase (`main_window` → `MainWindow`). Classe gerada: o mesmo nome com o sufixo `UI`.
- Atributos na ordem do documento (percurso em profundidade). Imports em ordem alfabética.
- O nome base do arquivo deve gerar um identificador Python válido, senão a criação do formulário é recusada.
- Saída determinística: mesmo `.pydeiform` → mesmos bytes.
- O arquivo é sempre regravado por inteiro.

## 6.3. Edição do código do usuário

`pydei.designer.code.ensure_method(path, class_name, method_name, is_async)`:

1. Lê o arquivo, detectando a quebra de linha usada (LF ou CRLF) e a indentação do corpo da classe.
2. Analisa o código com o `parso` e localiza a classe.
3. Se o método já existe, não faz nada.
4. Se não existe, insere ao final do corpo da classe:

   ```python

       def on_button1_click(self, event):
           pass
   ```

   ou `async def`, conforme a escolha do usuário.
5. Grava o arquivo. Todo o restante do conteúdo permanece idêntico, byte a byte.

Erros (classe não encontrada, arquivo com erro de sintaxe que impede localizar a classe) são informados ao usuário, e o arquivo não é alterado.

Casos que os testes devem cobrir: comentários dentro e depois da classe, linhas em branco no fim, decorators, classes aninhadas, docstrings, indentação com tabs, CRLF, arquivo sem quebra de linha final, outras classes antes e depois.

## 6.4. Criação de projetos e formulários

`create_project(path, name)` gera a estrutura da seção 5.2 dos requisitos, com um formulário `main_window` contendo um `Column` raiz com `expand = true`.

`pyproject.toml` gerado:

```toml
[project]
name = "my_project"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = ["pydei-runtime"]

[tool.pydei]
main_form = "src/forms/main_window.pydeiform"
```

`src/main.py` gerado:

```python
from pydei.runtime import run

from forms.main_window import MainWindow

if __name__ == "__main__":
    run(MainWindow)
```

`create_form(folder, form_name)` gera os três arquivos: o `.pydeiform` (Form com `Column` raiz), o `_ui.py` e o `.py` do usuário:

```python
from .main_window_ui import MainWindowUI


class MainWindow(MainWindowUI):
    pass
```

A pasta `src/forms/` não tem `__init__.py` (namespace package). `python src/main.py` funciona porque o Python coloca `src/` no caminho de importação, e o import relativo `from .main_window_ui` funciona dentro do pacote `forms`.

A leitura do `pyproject.toml` usa `tomllib`, da biblioteca padrão. Escrita de TOML só acontece na criação do projeto, a partir de um template de texto, sem dependência extra.

---

# 7. Runtime

## 7.1. Componentes PyDEI

O código do usuário não manipula controles do Flet diretamente. Cada componente é uma classe PyDEI (`pydei.runtime.components`) que:

- Expõe as propriedades do `ComponentSpec` como atributos Python tipados (`self.label1.value = "Hi"`).
- Atualiza a tela automaticamente ao alterar uma propriedade, sem `page.update()`.
- Traduz nomes e valores do PyDEI para o Flet (`text` → conteúdo do botão, `alignment` → enum do Flet etc.).
- Oferece o controle Flet original em `.control`, como saída de emergência documentada.

Motivos:

- A lógica do usuário não depende do Flet (seção 10.4 dos requisitos), o que permite trocar o renderizador sem quebrar projetos.
- O autocomplete mostra só as propriedades documentadas do PyDEI.
- A experiência fica próxima à do Delphi: alterar a propriedade já reflete na tela.

## 7.2. Classe base `Form`

Ao instanciar `MainWindow()`:

1. Localiza o `.pydeiform` pelo atributo `__pydeiform__`, relativo ao arquivo onde a classe `UI` foi definida.
2. Carrega e valida o documento com o Core.
3. Constrói os componentes PyDEI e os controles Flet correspondentes.
4. Atribui cada componente ao atributo de mesmo nome (`self.button1`).
5. Liga os eventos: para cada `events` do documento, procura o método na instância. Método inexistente gera um aviso no log, não um erro.

## 7.3. `run()`

`run(form_class)`:

1. Inicia o Flet (`ft.run`) com uma função principal assíncrona.
2. Guarda o loop de eventos em execução.
3. Instancia o formulário, aplica `title`, `width` e `height` na janela e adiciona os filhos do `Form` à página.
4. Dispara `on_load`, se associado.

## 7.4. Despacho de eventos

O objeto de evento é um tipo do PyDEI, não do Flet:

```python
@dataclass
class Event:
    name: str            # "on_click"
    sender: Component    # componente que disparou
    data: object | None  # dado do evento, quando houver (por exemplo, o texto em on_change)
```

| Tipo do método | Execução |
|---|---|
| `async def` | `await` no loop de eventos do Flet. |
| `def` | Executado numa thread de trabalho (`asyncio.to_thread`), para não congelar a interface. |

Atualizações de tela feitas a partir de uma thread de trabalho são repassadas ao loop principal (`loop.call_soon_threadsafe`). Assim, o código do usuário pode alterar propriedades em métodos síncronos sem se preocupar com threads.

Exceções em métodos de evento:

- São capturadas pelo Runtime.
- O traceback completo vai para o `stderr`.
- Uma mensagem curta aparece na janela (SnackBar) com o nome do método e o erro.
- A aplicação continua rodando.

---

# 8. Studio (interface)

## 8.1. Abertura

O Studio é iniciado com o caminho de um projeto:

```text
uv run pydei-studio examples/hello
```

- Se a pasta tem um `pyproject.toml` com `[tool.pydei]`, o projeto é aberto.
- Se a pasta está vazia ou não existe, o Studio oferece criar um projeto ali (`create_project`).
- Ao abrir, o formulário indicado em `main_form` é carregado.

## 8.2. Layout da janela

```text
┌──────────────────────────────────────────────────────────────────────┐
│ [New Form] [Open Form ▾] [Save]  [Run ▶] [Stop ■]      main_window   │
├──────────────┬────────────────────────────────────┬──────────────────┤
│ PALETTE      │ DESIGN AREA                        │ OBJECT INSPECTOR │
│  Layouts     │ ┌─ Form ─────────────────────────┐ │ button1 : Button │
│   Column     │ │┌─ column1 ────────────────────┐│ │ [Props][Events]  │
│   Row        │ ││ Hello                        ││ │ name   [button1] │
│  Controls    │ ││ ─────── drop here ─────────  ││ │ text   [Click me]│
│   Label      │ ││ [ Click me ]  ◄ selected     ││ │ disabled [ ]     │
│   Button     │ │└──────────────────────────────┘│ │ expand   [ ]     │
│   TextField  │ └────────────────────────────────┘ │                  │
├──────────────┤                                    │                  │
│ TREE         │                                    │                  │
│ ▾ main_window│                                    │                  │
│  ▾ column1   │                                    │                  │
│     label1   │                                    │                  │
│     button1  │                                    │                  │
└──────────────┴────────────────────────────────────┴──────────────────┘
```

Todos os textos da interface ficam em inglês, num único módulo de textos separado do código (RNF-012).

> **A partir da 0.2**, o Studio tem duas janelas: a principal (menu, barra de atividades, Explorer, área central e console) e a do designer, com o layout acima sem a barra de ferramentas. Ver `specs/2026-12-09-project-explorer-design.md`.

## 8.3. Área de design

- O formulário é desenhado pelo mesmo renderizador do Runtime, em **modo design**, garantindo fidelidade entre design e execução.
- No modo design, cada componente é envolvido por um invólucro que:
  - desenha a borda de seleção;
  - seleciona ao clicar;
  - bloqueia a interação real (o botão não dispara, o campo não recebe texto);
  - torna o componente arrastável, para mover e reordenar.
- Cada container mostra **faixas de inserção** entre os filhos (e uma faixa quando está vazio). A faixa sob o cursor fica destacada durante o arraste. É o indicador de inserção do RF-004.
- Soltar um item da paleta numa faixa chama `add_component`. Soltar um componente existente chama `move_component`.
- A tecla Delete remove o componente selecionado.
- Após cada operação, a área de design é reconstruída a partir do documento.

Limitações conhecidas, aceitas na 0.1:

- As faixas de inserção ocupam espaço e alteram levemente o layout no modo design.
- Reconstruir a área inteira a cada operação é simples, mas pode ficar lento em formulários grandes. A meta de 50 ms com 200 componentes (RNF-003) será tratada na 0.4, com atualização parcial.

## 8.4. Árvore de componentes

- Mostra a hierarquia do formulário, com indentação.
- Clicar seleciona o componente, sincronizado com a área de design e o Object Inspector.

## 8.5. Object Inspector

**Aba Properties:**

- Campo `name`, validado ao confirmar.
- Um editor por propriedade, conforme o tipo no `PropSpec`: texto, número (com validação), caixa de seleção para `bool` e lista para `choices`.
- Valor inválido mostra o erro no próprio campo e não altera o documento.

**Aba Events:**

- Uma linha por evento do componente, com o nome do método associado.
- Botão **Create**: sugere o nome padrão (seção 6.1), pergunta "sync" ou "async", associa o evento no documento, salva o formulário, regenera o `_ui.py` e chama `ensure_method` no `.py` do usuário.

## 8.6. Salvar, abrir e criar formulários

- **Save** (Ctrl+S): grava o `.pydeiform` e regenera o `_ui.py`.
- **Open Form**: lista os arquivos `.pydeiform` do projeto.
- **New Form**: pede o nome (identificador válido em snake_case) e chama `create_form` na pasta `src/forms/`.
- Alterações não salvas ficam indicadas no título. O Studio pergunta antes de trocar de formulário ou fechar.

## 8.7. Executar

- **Run** salva tudo e executa `python src/main.py` num processo separado, com o diretório do projeto como diretório de trabalho.
- Na 0.1, o interpretador é o mesmo do Studio (`sys.executable`). O interpretador próprio do projeto é escopo da 0.2.
- A saída do processo vai para a aba Console do painel inferior (0.2): stdout e stderr chegam separados, e o stderr aparece destacado. O console guarda até 5 000 linhas.
- O app roda com `PYTHONUNBUFFERED=1`, `PYTHONIOENCODING=utf-8` e `PYDEI_STUDIO=1`. Com `PYDEI_STUDIO=1`, o runtime traz a janela do app para a frente.
- **Stop** encerra o processo; **Restart** encerra e executa de novo. Os detalhes estão em `specs/2026-12-08-run-console-design.md`.

---

# 9. Testes

## 9.1. Estratégia

| Pacote | Testes | Cobertura |
|---|---|---|
| `pydei-core` | Unitários: modelo, validação, serialização determinística, ida e volta, campos desconhecidos, JSON Schema publicado igual ao gerado. | 100% de linhas e branches (RNF-015) |
| `pydei-designer` | Unitários: operações, nomes, geração do `_ui.py` com arquivos de referência, `ensure_method` com arquivos de referência para todos os casos da seção 6.3, criação de projeto e formulário. | 100% de linhas e branches |
| `pydei-runtime` | Unitários sem janela: tradução de propriedades para controles Flet, ligação de eventos, despacho síncrono e assíncrono, tratamento de exceções. | Melhor esforço |
| `pydei-studio` | Roteiro de aceitação manual (seção 10). | — |

Testes de fronteira:

- Um teste executa `python -c "import pydei.core"` em processo separado e verifica que `flet` não aparece em `sys.modules`. O mesmo vale para `pydei.designer`.

## 9.2. Integração contínua

O workflow `.github/workflows/ci.yml` roda em cada PR e push para `develop` e `main`, sempre em `windows-latest`. Ele tem três jobs:

- `test`, em Python 3.12 e 3.14: `pytest` completo e cobertura de 100% (linhas e branches) em `pydei.core` e `pydei.designer`;
- `lint`: `ruff check` e `ruff format --check`;
- `docs`: `mkdocs build --strict`.

Os quatro checks são obrigatórios para mesclar em `develop` e `main`. O dono pode passar por cima da exigência, o que é necessário para o push do `git flow release finish`. Os detalhes estão em `specs/2026-12-08-ci-design.md`.

---

# 10. Critérios de aceitação

Correspondência com a seção 20.4 dos requisitos. A aceitação usa o projeto `examples/hello`, criado pelo próprio Studio.

| # | Critério (requisitos 20.4) | Como verificar |
|---|---|---|
| 1 | Formulário criado sem editar o JSON | Manual: New Form e montagem pelo designer. |
| 2 | Adicionar, reordenar e mover entre containers | Manual. Testes de `add_component` e `move_component`. |
| 3 | Propriedades alteradas pelo Object Inspector | Manual. Testes de `set_prop`. |
| 4 | Salvar e reabrir sem perda | Teste automatizado de ida e volta, mais manual. |
| 5 | Botão com método síncrono e outro com assíncrono, sem congelar | Manual: um método `def` com `time.sleep(3)` e um `async def` com `await asyncio.sleep(3)`; durante a espera, o campo de texto continua aceitando digitação. Testes de despacho. |
| 6 | Formulário executado pelo runtime Flet | Manual: Run. |
| 7 | Alterações visuais não apagam código manual | Manual mais testes de `ensure_method`. |
| 8 | Criação de método preserva o arquivo byte a byte | Testes de referência da seção 6.3. |
| 9 | Formulário se reorganiza ao redimensionar a janela | Manual: Row com `expand` e `wrap`, janela redimensionada. |
| 10 | Core testável sem Flet | Teste de fronteira da seção 9.1. |

Critério adicional (RF-021): o projeto `examples/hello` executa com `python src/main.py` fora do Studio.

---

# 11. Plano de entrega

| Etapa | Conteúdo | Pronto quando |
|---|---|---|
| 1. Fundação | Workspace `uv`, quatro pacotes vazios, licenças, `ruff`, `pytest`, teste de fronteira. | `uv run pytest` passa. |
| 2. Validações técnicas | Testes descartáveis de três riscos (seção 12). | Riscos confirmados ou especificação ajustada. |
| 3. Core | Modelo, registro, validação, serialização, JSON Schema. | Testes com 100% de cobertura. |
| 4. Designer (lógica) | Operações, nomes, `_ui.py`, `ensure_method`, criação de projeto e formulário. | Testes com 100% de cobertura. |
| 5. Runtime | Componentes, renderizador, `Form`, eventos, `run()`. | Projeto criado pela etapa 4 executa com `python src/main.py`. |
| 6. Studio | Janela, paleta, área de design, árvore, Inspector, salvar, abrir, novo formulário, Run. | Roteiro manual funciona. |
| 7. Aceitação | Projeto `examples/hello` e os critérios da seção 10. | Todos os critérios atendidos. |

---

# 12. Riscos técnicos a validar na etapa 2

| Risco | Validação | Plano B | O que a documentação do Flet 1.1 já respondeu | Resultado (Tarefa 2, 2026-12-07) |
|---|---|---|---|---|
| Arrastar e soltar aninhado no Flet: componentes arrastáveis dentro de containers que também recebem itens. | Teste mínimo com `Draggable` e `DragTarget` aninhados. | Arrastar só da paleta, e mover ou reordenar com botões e atalhos (subir, descer, mover para container). | **Parcial.** No `on_accept`, o `Draggable` solto chega em `e.src`, e o `data` dele (`"new:<tipo>"`, `"move:<id>"`) identifica a operação. O evento não tem `e.data`, `e.x` nem `e.y`. Destaque da faixa: `on_will_accept` e `on_leave`. **Falta validar** o comportamento com `Draggable` e `DragTarget` aninhados. | **Confirmado (Tarefa 14).** Com entrada de mouse simulada no Windows (SendInput DPI-aware) e o próprio Studio: soltar da paleta numa faixa adiciona; arrastar um componente existente para outra faixa reordena ou move entre containers (inclusive para dentro de uma Row aninhada); `on_will_accept`/`on_leave` destacam a faixa; `e.src.data` traz `new:<tipo>`/`move:<id>`. Observação: uma coluna com `scroll` envolvendo os `Draggable` da paleta impediu o início do arraste; a paleta não rola. |
| Atualizar controles Flet a partir de métodos síncronos executados em thread de trabalho. | Teste mínimo com `asyncio.to_thread` e `call_soon_threadsafe`. | Executar métodos síncronos no loop e documentar o uso de `async def` para tarefas demoradas. | **Confirmado o desenho.** No Flet 1.x, handlers síncronos rodam no próprio loop e congelam a interface, o que justifica o `asyncio.to_thread`. Alterar propriedades de outra thread é permitido; o `update()` explícito precisa rodar na thread do loop (`call_soon_threadsafe` ou `page.run_task`). `control.update()` gera erro se o controle ainda não está na página. `ft.run` aceita `main` assíncrona. O teste mínimo continua recomendado, para confirmar na prática. | **Confirmado.** `spikes/thread_update.py` rodou os dois handlers automaticamente: `async def` com `asyncio.sleep(3)` e `asyncio.to_thread` com `time.sleep(3)` + `call_soon_threadsafe(text.update)`; nos dois casos o loop continuou respondendo (~28 ticks de 100 ms em 3 s) e o texto final foi atualizado sem erro. `ft.run` aceita `main` assíncrona. |
| Suporte do `parso` à sintaxe do Python 3.13 e 3.14. | Analisar arquivos com sintaxe recente e verificar a localização correta de classes e métodos. | Inserção textual guiada pelo `ast` da biblioteca padrão, que localiza a classe; a inserção é feita por texto, sem reescrever o arquivo. | Não se aplica. | **Confirmado, com ressalva.** `parso.parse(code)` (sem `version`) analisa `type X = ...`, `class Box[T]:`, f-string aninhada (PEP 701) e `except*` sem erros; `iter_classdefs()` encontra as classes, a extensão da classe cobre todo o corpo e `get_code()` é idêntico. Com `version="3.13"`/`"3.14"` o parse também funciona, mas `iter_errors` acusa falsos erros nessas construções. Decisão: usar `parso.parse(text)` sem `version` e não depender de `iter_errors`. |

Outros fatos da documentação do Flet 1.1 que afetam a implementação:

- Diálogos e SnackBar abrem com `page.show_dialog(...)` e fecham com `page.pop_dialog()`; `page.open` e `page.close` não existem mais.
- O título da janela é `page.title`; o tamanho é `page.window.width` e `page.window.height`. A confirmação de fechamento usa `page.window.prevent_close` e `page.window.on_event`.
- O Flet chama `update()` automaticamente ao fim de cada handler.

Para consultas sobre a API do Flet durante a implementação, use o agente `flet-specialist`.

---

# 13. Decisões tomadas nesta especificação

Decisões técnicas que os requisitos não definiam. Revise antes da implementação:

1. **Quatro pacotes na 0.1** (`core`, `runtime`, `designer`, `studio`). Componentes e renderizador Flet ficam dentro do `runtime` até existir um segundo renderizador.
2. **`pydei-designer` como pacote MIT sem interface**, com toda a lógica de design, para ser testável sem janelas e reaproveitado pela CLI na 0.5.
3. **Modelo do Core em `dataclasses`**. Era Pydantic até a 0.4 (item 68). O JSON Schema (RF-027) é escrito à mão, e um teste o compara com os campos do modelo.
4. **Componentes PyDEI como camada sobre o Flet**, com atualização automática da tela e acesso ao controle Flet em `.control`.
5. **Propriedades com valor padrão não são gravadas** no `.pydeiform`, deixando os arquivos menores e os diffs mais limpos.
6. **Métodos síncronos rodam em thread de trabalho**, com as atualizações de tela repassadas ao loop principal.
7. **Faixas de inserção** como indicador visual de onde o componente vai entrar. Trocadas na 0.4 por uma linha sobreposta (item 58).
8. **Área de design reconstruída por inteiro a cada operação**, com a otimização adiada para a 0.4.
9. **Na 0.1, o Studio executa o projeto com o próprio interpretador** e mostra a saída no terminal.
10. **Renomear um componente não altera o código do usuário** na 0.1.
11. **Ligação entre a classe gerada e o `.pydeiform` pelo atributo `__pydeiform__`** no `_ui.py`, além da convenção de nomes.
12. **Documentação em MkDocs 1.6.1 + mkdocs-material 9.8.2**, no grupo de dependências `docs` da raiz; a Tarefa 1 verifica `mkdocs build --strict`.
13. **Nomes reservados pela classe `Form`**: `components`, `controls`, `handler`, `load_event` e `page` não podem ser nomes de componentes, porque o atributo gerado esconderia o membro da classe.
14. **`check_value(prop, value)` no Core**, compartilhado por `validate`, `ops.set_prop` e pelos componentes do runtime, que não podem importar o designer.
15. **O nome do formulário é o nome do arquivo**: `load_form` usa o nome-base do arquivo antes de validar, e o Studio não renomeia formulários na 0.1.
16. **`TextField.value` é lido do controle Flet**, porque o usuário altera o valor digitando.
17. **Parar a execução encerra a árvore de processos** (`taskkill /T /F` no Windows), senão a janela do app (`flet.exe`) continuaria aberta. Desde a 0.3, só depois de pedir que o app feche (item 46).
18. **`expand` falso não é repassado ao Flet** (fica `None`): o Flet 1.1.4 envolve em `Expanded` qualquer controle com `expand` diferente de `None`, o que quebra a `Row` com `wrap`.
19. **Eventos criados pelo Studio gravam o formulário na hora**, porque o `.py` do usuário já ganhou o método.
20. **Ambiente por projeto com `uv sync`** (0.2): o Studio sincroniza o `.venv` do projeto ao abrir e antes de cada Run, e executa o app com esse interpretador. Até a publicação no PyPI (0.5), o `pydei-runtime` vem do workspace do Studio como dependência editável em `[tool.uv.sources]`. `[tool.pydei] python` escolhe a versão do Python. Detalhes em `specs/2026-12-08-project-env-design.md`.
21. **Editor de código com Monaco num WebView2** (0.2): o `flet-code-editor` foi descartado (texto inteiro a cada tecla, sem virtualização, uma seleção só) e o `flet-webview` 1.1.4 não funciona no Windows. O editor é uma extensão Flet própria sobre o `webview_flutter_windows`, com o Monaco servido localmente; o Studio passa a rodar num cliente compilado com `flet build`, e `uv run pydei-studio` usa esse cliente (`build/windows/*.exe`). Medições e riscos em `specs/2026-12-08-editor-validation-design.md`.
22. **Cliente do Studio e pacote `pydei-editor`** (0.2): o controle `CodeEditor` e a extensão Dart ficam num pacote próprio (`pydei-editor`, MIT), para o cliente instalar só o que precisa. O cliente é compilado na máquina de quem desenvolve por `scripts/build_client.py` e copiado para `build/studio-client/` com o executável renomeado para `flet.exe`; o Studio aponta o `FLET_VIEW_PATH` para essa pasta (a pasta `build/windows` do diretório atual teria prioridade, por isso o Studio avisa). O Monaco não vai para o git: o script baixa a versão fixada em `monaco.json` e confere o SHA-512. O CI roda só os testes de Python, sem cliente. Atualização do Monaco: `docs/operacao/monaco.md`. Resultados em `specs/2026-12-08-studio-client-design.md`.
23. **Studio em duas janelas, com Explorer** (0.2): a janela principal e a do designer são dois `ft.run_async` no mesmo processo, compartilhando o `StudioState`; fechar o designer só o esconde. O Explorer lista o projeto sem `.venv`, `__pycache__`, `.git` e o que o `.gitignore` da raiz ignora (subconjunto próprio do formato, porque o `pathspec` é MPL-2.0); apagar vai para a Lixeira (`send2trash`, BSD-3-Clause); `pyproject.toml`, `src/main.py` e o form principal são protegidos; renomear forms continua para a 0.4. A lógica fica em `pydei.designer.files`. Detalhes em `specs/2026-12-09-project-explorer-design.md`.
24. **Editor com abas** (0.2): um único `CodeEditor` com um *model* do Monaco por arquivo (`open_document`, `show_document`, `close_document`, `replace_text`, `mark_saved`, `rename_document`, `get_text`); a marca de alteração vem do `getAlternativeVersionId` do Monaco comparado com a versão salva. A regra das abas (prévia, fixar, fechar, renomear) fica em `pydei.studio.tabs` e a leitura e escrita de texto em `pydei.designer.textfile` (só UTF-8, até 1 MB, BOM e LF/CRLF preservados; assinatura `(mtime_ns, size)` para detectar mudança no disco). Fechar aba ou o Studio pergunta Save / Don't Save / Cancel; Run salva tudo antes. O `_ui.py` de um form abre somente leitura. Detalhes em `specs/2026-12-13-tabbed-editor-design.md`.
25. **Busca e substituição** (0.2): dentro do arquivo, a caixa de busca do Monaco (Ctrl+F, Ctrl+H), aberta também pelo menu Edit com `CodeEditor.run_action`. No projeto, `pydei.designer.search` percorre os arquivos de `list_tree`, lê com `read_text_file` (pula os grandes e os que não são UTF-8) e busca por linha com o `re`; colunas em unidades UTF-16, como no Monaco; até 500 resultados (eram 2000; ver item 38). O painel (`pydei.studio.search_panel`) busca numa thread depois de 300 ms sem digitar, descarta resultados de buscas antigas e abre o achado com `CodeEditor.reveal`; um `.pydeiform` aberto pela busca fica somente leitura, porque quem o edita é o designer. Ripgrep foi descartado por ser executável externo. Detalhes em `specs/2026-12-13-search-replace-design.md`.
26. **Integração entre designer e editor** (0.2): "Create" e "Open" no Inspector e o duplo clique num componente (primeiro evento do componente) levam ao método no editor (`pydei.studio.event_flow`). Com o `.py` aberto numa aba, o texto da aba vence: `pydei.designer.plan_method` calcula as linhas a inserir e o `CodeEditor.insert_text` as aplica como edição (desfazível, aba alterada, disco intocado); com o arquivo fechado, `ensure_method` grava no disco. O código é editado antes de gravar a ligação do evento, então uma falha não deixa o form apontando para um método inexistente. Detalhes em `specs/2026-12-13-designer-editor-design.md`.
27. **Identidade visual do Studio** (0.2): direção "azul e dourado do Python", em tema escuro e claro. `pydei.studio.theme` guarda os dois conjuntos de cores (`DARK`, `LIGHT`) e os mapeia nos papéis do `ColorScheme` do Flet; os demais módulos só usam `ft.Colors.<papel>`, e um teste falha se aparecer cor fixa fora do `theme.py`. A troca (View > Theme: Dark, Light, System) restiliza as duas janelas e o Monaco (`pydei-dark`, `pydei-light`) sem reconstruir nada, e fica salva no `SharedPreferences`. A área de design fica com o tema padrão do runtime (como no Delphi), dentro de um `Card` para que o texto do formulário também siga esse tema. Ícones da barra lateral e logo em SVG em `pydei/studio/assets/`; `scripts/build_logo.py` (Pillow, só no desenvolvimento) gera o `logo.png` e o `logo.ico`. Detalhes em `specs/2026-12-13-visual-identity-design.md`.
28. **Cliente do language server** (0.2): o `pylsp` roda no ambiente do Studio (`sys.executable -m pylsp`), e a configuração `pylsp.plugins.jedi.environment` aponta o Jedi para o Python do `.venv` do projeto; nada é instalado no projeto. `pydei.studio.lsp.LanguageServer` (sem Flet) usa o `python-lsp-jsonrpc`, guarda o texto de cada documento Python aberto (sincronização incremental, posições em UTF-16) e reabre tudo depois de uma queda; reinicia em 1 s e desiste após três quedas em 60 s. O Monaco emite cada edição (`CodeEditor.on_edit`) já no formato do LSP. Depois de cada `uv sync` bem-sucedido, o servidor inicia, ou reinicia se o carimbo do ambiente mudou (`pyproject.toml`, `uv.lock`, `.venv/pyvenv.cfg`), e para com o Studio. As escritas no pipe passam por uma thread própria: um `pylsp` travado não trava o Studio. Detalhes em `specs/2026-12-13-language-server-client-design.md`.
29. **Diagnósticos** (0.2): o `pylsp` analisa com o pyflakes (`python-lsp-server[pyflakes]`) e publica os diagnósticos cerca de 0,5 s depois da última edição. `pydei.studio.problems` (sem Flet) guarda os problemas de cada documento aberto; o `EditorArea` pinta as marcas com `CodeEditor.set_markers` (`setModelMarkers` do Monaco), mostra o total na aba (vermelho com erro, dourado só com avisos) e avisa a aba Problems do painel de baixo, que lista os problemas dos arquivos abertos e leva à linha com um clique. Quando o servidor para ou cai, `LanguageServer.on_reset` limpa tudo; os diagnósticos voltam quando ele reabre os documentos. Um teste com o `pylsp` real exige p95 ≤ 1 s (RNF-005). Detalhes em `specs/2026-12-13-diagnostics-design.md`.
30. **Autocomplete** (0.2): o `index.html` registra um provedor de sugestões para Python que pede `complete` e `resolve` ao Python pela ponte do Dart; o `EditorArea` repassa ao `pylsp` (`textDocument/completion` e `completionItem/resolve`) com prazo de 5 s e responde `[]` em erro, prazo estourado ou servidor parado. O cliente declara `snippetSupport` e liga `jedi_completion.include_params`, então métodos entram com parâmetros. Depois do `initialize`, o `LanguageServer` aquece o Jedi com um documento virtual (`__pydei_warmup__.py`, fora do disco e de `_docs`); um `initialize` com erro desiste sem reinício. Antes do sync, o servidor para quando `pyproject.toml` ou `uv.lock` mudou desde que ele subiu (e sempre antes do `recreate`), para o Jedi não prender arquivos do `.venv`; depois de um sync que falhou, ele volta com um carimbo que força a próxima parada. Um teste com o `pylsp` real exige p95 ≤ 500 ms (RNF-004). Detalhes em `specs/2026-12-14-autocomplete-design.md`.
31. **Ir para definição** (0.2): o `index.html` registra um provedor de definições para Python (F12, Ctrl+clique, Peek) que pede `definition` ao Python; o `EditorArea` repassa ao `pylsp` (`textDocument/definition`) e responde as posições com o texto dos arquivos fechados, que viram *models* auxiliares no Monaco (sem eles não há sublinhado no Ctrl+hover nem Peek). O `registerEditorOpener` transforma todo salto num evento `goto`, e o Studio abre o destino em aba de prévia, seleciona o símbolo e guarda a origem (até 100) para o Alt+←. Arquivos fora de `EditorArea.root` ou dentro do `.venv` abrem somente leitura e não são abertos no `pylsp`, para não encher a aba Problems. Detalhes em `specs/2026-12-24-go-to-definition-design.md`.
32. **Pendências da 0.1** (0.2): abrir ou criar outro form com alterações pergunta Save / Don't Save / Cancel. O "Recreate" repete a remoção do `.venv` por até 5 s, porque no Windows ela às vezes para no meio, e desiste com um erro claro se a pasta estiver em uso. O `examples/` passa no ruff com um `ruff.toml` próprio, que trata `pydei` como biblioteca, e um teste passa o ruff num projeto recém-criado. Detalhes em `specs/2026-12-24-pending-0.1-design.md`.
33. **Correções rápidas** (0.2): apagar no Explorer avisa das abas com alterações não salvas; salvar sem resposta do editor mostra uma mensagem e mantém a aba alterada; a falha ao iniciar o app vai para o console; com o tema System, o Monaco e a logo acompanham a troca do Windows; o Stop e o Run param o app numa thread. Detalhes em `specs/2026-12-24-quick-fixes-design.md`.
34. **Janela principal** (0.2): o Explorer usa linhas de 26 px com altura fixa, ícones por tipo e menu no botão direito, e mostra o `_ui.py` recolhido sob o form; o arquivo da aba ativa fica sempre selecionado, e ● marca alterações não salvas. A barra escolhe o arquivo a executar e a versão do Python, entre as que o `uv` encontra; trocar a versão grava `[tool.pydei] python` e recria o `.venv`, com confirmação. F5, Shift+F5 e Ctrl+Shift+F5 executam, param e reiniciam, também com o foco no Monaco. O painel inferior começa recolhido, é redimensionável e a altura fica nas preferências. Detalhes em `specs/2026-12-24-main-window-redesign-design.md`.
35. **Biblioteca de componentes** (0.2): a paleta virou cartões com ícone, busca e categorias recolhíveis; Button e TextField passaram para "Basic Controls". Os ícones ficam no Studio, com um genérico para componentes sem ícone próprio. O `Draggable` do Flet ignora `expand`, então cada cartão fica dentro de um `Container`. Detalhes em `specs/2026-12-24-component-library-design.md`.
36. **Inspetor** (0.2): as propriedades aparecem por categoria (campo `category` do `PropSpec`), com um editor por tipo, as alteradas em negrito e um botão que restaura o padrão. Os editores só são recriados quando a seleção muda, para manter o foco e o texto em digitação. No canvas, o `expand` passou a ter efeito onde o Flutter tem limite de espaço, e os componentes não recebem foco. Detalhes em `specs/2026-12-24-inspector-redesign-design.md`.
37. **Guia do usuário** (0.2): em inglês, em `docs/guide/`, num site único em inglês, com os documentos de desenvolvimento numa seção em português. O GitHub Pages publica só a partir do `main`. Um teste compara as tabelas de componentes do guia com o registro. Detalhes em `specs/2026-12-24-user-guide-design.md`.
38. **Aceitação** (0.2): o limite da busca no projeto caiu de 2000 para 500 resultados, porque desenhar 2000 parava o Studio por cerca de 1 s. O autocomplete filtra só pelo nome, sem os parênteses do rótulo do pylsp. A borda do painel segue a posição do ponteiro, porque o Flet descarta eventos de arraste dentro do `drag_interval`. O cliente tem `company = "PyDEI"` e `product = "PyDEI Studio"`, o que define a pasta das preferências. Detalhes em `aceitacao-0.2.md`.
39. **Debugger** (0.3, validação): o app em depuração roda com `python <pasta do debugpy do Studio> --listen 127.0.0.1:<porta> --wait-for-client <arquivo>`, com o Python do projeto, e o Studio se conecta à porta. O `AppRunner` e o console não mudam. O `attach` leva `rules` que tiram o `pydei-runtime` e o `pydei-core` do código do usuário, porque a instalação editável fica fora do `site-packages`; sem isso, o debugger não para nos erros de `async def`. Resultados dos protótipos em `specs/2026-12-25-debugpy-validation-design.md`.
40. **Cliente do debugger** (0.3): a classe `Debugger` (`debugger.py`, sem Flet) fica ao lado do `AppRunner`, que ganhou só `start(debug=True)`. As mensagens usam os streams do `pylsp_jsonrpc`. O `subProcess` do debugpy fica desligado, porque ligado ele trava apps que abrem outro processo Python. Sem conexão em 30 s, o app é encerrado, com o motivo no console. Detalhes em `specs/2026-12-25-debug-client-design.md`.
41. **Breakpoints** (0.3): a classe `Breakpoints` (Studio, sem Flet) é a fonte da verdade, e o Monaco move as marcas com as edições e avisa. Ficam nas preferências do Studio, num arquivo por projeto, e o leitor de tela anuncia quando um é marcado ou retirado (região `aria-live` da página). As preferências deixaram o `SharedPreferences` do Flet, um arquivo só que dois Studios abertos sobrescreviam: `pydei.studio.preferences` grava um arquivo por preferência em `%APPDATA%\PyDEI\PyDEI Studio\prefs`. A linha de um `def` ou `class` vira a primeira instrução do corpo. A parte em Dart passou a repassar ao Python toda mensagem que não trata, então avisos novos da página não exigem mais compilar o cliente. Num Ctrl+Z, o `getAlternativeVersionId()` do Monaco só volta ao número antigo depois do aviso de mudança; por isso a página o consulta em seguida, o que também corrigiu a aba que continuava alterada depois de desfazer tudo. Detalhes em `specs/2026-12-25-breakpoints-design.md`.
42. **Depuração na janela principal** (0.3): o F5 passou a depurar (ou continuar) e o Ctrl+F5 a executar, como no VS Code. `DebugControls` liga o `Debugger` à página e ao editor; seus botões só aparecem na depuração. O Windows não deixa um programa em segundo plano vir para a frente, e o `to_front` do Flet era ignorado; `pydei.studio.foreground` envia um evento de mouse vazio, que dá esse direito, e o repassa ao cliente Flet. O destaque da linha atual é uma decoração do Monaco e acompanha as edições. Detalhes em `specs/2026-12-25-debug-controls-design.md`.
43. **Call stack e variáveis** (0.3): aba Debug no painel inferior (`DebugPanel`), aberta quando o app para, mas não a cada passo. Os componentes do runtime ganharam `__repr__` (nome e propriedades fora do padrão, com a senha escondida) e `__dir__` (nome e propriedades), que o debugpy usa para mostrar o objeto; o `print` do usuário melhora junto. O mouse sobre um nome ou atributo mostra o valor, sem nunca avaliar chamadas. Detalhes em `specs/2026-12-25-debug-variables-design.md`.
44. **Parada em exceções** (0.3): pelo filtro `userUnhandled` do debugpy, ligado por padrão e sem mudar o runtime. O filtro `raised` não é oferecido, porque para nos erros tratados e repete paradas. O erro aparece embaixo da linha, numa *view zone* do Monaco, sempre como texto puro. Detalhes em `specs/2026-12-25-debug-exceptions-design.md`.
45. **Traceback clicável** (0.3): no console, o trecho `File "...", line N` é um link sublinhado que abre o arquivo na linha (bibliotecas só para leitura). **Go to Last Error** (F4 e menu Run) vai à última linha de traceback que está no código do usuário, pulando bibliotecas e arquivos `_ui.py`. Alt+← volta. Detalhes em `specs/2026-12-25-traceback-links-design.md`.
46. **Stop gracioso e erros da tela** (0.3): o Stop pede que a janela do app feche (`taskkill` sem `/F`, o mesmo caminho do X) e só encerra a árvore de processos depois de 5 s, num segundo Stop, ou quando o app não tem janela ou está parado no debugger. O runtime escreve no stderr, como `Display error: ...`, o que chega ao `page.on_error`; o cliente padrão já envia esses erros. Detalhes em `specs/2026-12-25-graceful-stop-design.md`.
47. **Configurações de execução** (0.3): `[[tool.pydei.run]]` no `pyproject.toml`, com nome, arquivo, argumentos, pasta e variáveis; ao salvar, só esses blocos mudam. O valor das variáveis em `local_env` fica nas preferências do Studio, e uma variável nova já vem como local, para uma senha não ir para o Git. A barra lista configurações e arquivos, e a escolha é lembrada por projeto. Detalhes em `specs/2026-12-25-run-configurations-design.md`.
48. **Pendências da 0.3** (0.3): o Studio reconhece o duplo clique sozinho, em até 0,4 s, para não atrasar o clique simples nos componentes e nas abas; o Console e a aba Debug usam Consolas, porque o Flet aceita uma fonte só; o `uv sync` ignora `UV_PROJECT_ENVIRONMENT`; um teste amarra as cores do `index.html` ao `theme.py`. Detalhes em `specs/2026-12-25-pending-0.3-design.md`.
49. **Pequenas correções** (0.3): "Code changed" também quando um form muda no disco; "Copy all" no Console; quem encerrou o app é decidido sob uma trava, para o Console mostrar o código de saída de um app que terminou sozinho. Detalhes em `specs/2026-12-25-small-fixes-0.3-design.md`.
50. **Controles dos componentes da 0.4** (decidido, a implementar): Grid é `ResponsiveRow`, Stack é `Stack`, ScrollView é uma coluna ou linha com `scroll`, TabView é `Tabs` com `TabBar` e o conteúdo trocado no `on_change` (sem `TabBarView`), Table é `DataTable` com linhas sob demanda, TextArea é `TextField` com várias linhas, Select é `Dropdown` (trocado depois, ver o item 57), e CheckBox e Image são os controles de mesmo nome. O Dialog é um formulário próprio, com os três arquivos, mostrado como `AlertDialog`, que devolve o resultado a quem o abriu. Medições em `specs/2026-12-25-components-validation-design.md`.
51. **Canvas da 0.4** (decidido, a implementar): um indicador sobreposto substitui as faixas de inserção, e o designer fica igual ao app, pixel a pixel, exceto nos containers vazios. Contorno, etiqueta e alças também são sobrepostos, com as alças dentro do componente. Zoom e pan pelo `InteractiveViewer`; o tema claro ou escuro do app é definido no `Container` do formulário. Detalhes em `specs/2026-12-25-components-validation-design.md`.
52. **Tipos de propriedade** (0.4): cor (`#RRGGBB` ou papel do tema), espaçamento (número ou lados com nome) e valor automático (`None`). O `schema_version` continua 1, porque uma versão antiga preserva o que não conhece. Um `Container` em volta de todo componente recebe tamanho, margem, `expand`, `visible` e `tooltip`; existe sempre, para o código poder mudar a aparência com o app aberto. Detalhes em `specs/2026-12-25-property-types-design.md`.
53. **Editores do Object Inspector** (0.4): os campos de texto continuam, com um botão ao lado que abre as cores, as fontes ou os quatro lados. A lista de fontes vem do DirectWrite, com os nomes que o Flutter conhece. Uma busca filtra as propriedades por nome ou categoria. Detalhes em `specs/2026-12-25-inspector-editors-design.md`.
54. **Undo/redo** (0.4): `StudioState.apply` guarda o texto do formulário e a seleção antes de cada mudança, até 100 passos por formulário aberto. Voltar ao texto salvo tira a marca de alterado. Depois de desfazer, o Inspector refaz os campos, porque o Flutter também desfaz o texto do campo com foco e o antigo gravaria de volta. Detalhes em `specs/2026-12-25-undo-redo-design.md`.
55. **Copy/paste e seleção múltipla** (0.4): `StudioState.selected` é uma lista, e as operações do designer recebem vários componentes. A cópia fica na memória do Studio, não na área de transferência do Windows. Os eventos do Flet não dizem se Ctrl ou Shift está pressionado no clique, então `studio/keys.py` pergunta ao Windows. Detalhes em `specs/2026-12-25-copy-paste-design.md`.
56. **Designer pelo teclado** (0.4): só a árvore recebe as teclas, por um `TextField` somente leitura e invisível, porque o Flutter tira o foco de qualquer outro controle nas setas. Um `RadioGroup` vazio em volta de cada painel separa a ordem do Tab. Detalhes em `specs/2026-12-26-keyboard-designer-design.md`.
57. **Componentes simples** (0.4): TextArea, CheckBox, Select e Image. O registro ganhou o tipo `Options`, uma lista de textos diferentes, que no código é uma tupla. O Select usa o `DropdownM2`, que mostra e devolve o foco do teclado e tem a largura do TextField. No designer, `image_path` só aceita arquivos de `src/assets`, para abrir um projeto de outra pessoa não acessar a rede. Detalhes em `specs/2026-12-26-simple-components-design.md`.
58. **Componentes de layout** (0.4): Grid, Stack, TabView e Tab; o ScrollView virou a propriedade `scroll`. As propriedades que dependem do container ficam no registro do pai (`child_props`) e se perdem quando o componente sai dele. As páginas do TabView ficam todas na tela, só uma visível. No canvas, contorno, seleção e linha de inserção ficam numa `Stack` em volta de cada componente, e a posição vem do tamanho de cada um (`on_size_change`), porque o Flet não informa onde os controles estão. Detalhes em `specs/2026-12-26-layout-components-design.md`.
59. **Table e Dialog** (0.4): a Table é um cabeçalho sobre uma `ListView`, não um `DataTable`, cujo cabeçalho rola com as linhas; muda o item 50. `Dialog` é o segundo tipo de raiz de um `.pydeiform` (`ROOTS`), e o runtime desenha a caixa inteira dentro de um `AlertDialog`, para o canvas mostrar a mesma. `show()` espera numa thread, e `show_async()`, no loop. Um só tratador de teclas (`dialog.on_key`) serve ao app inteiro e age no diálogo de cima. O Flet não fecha um diálogo que ainda não apareceu, então o fechamento espera o primeiro `on_size_change` da caixa. Detalhes em `specs/2026-12-26-table-dialog-design.md`.
60. **Canvas: aparência e navegação** (0.4): `canvas_view.py` cuida do que está em volta do formulário (janela, zoom, pan, tema) e `design_area.py`, dos componentes. O `InteractiveViewer` fica com o zoom desligado, e o Studio trata a roda, porque a dele daria zoom e rolaria os containers ao mesmo tempo. O ponto agarrado é dividido pelo zoom. As alças são `Draggable` de um grupo próprio, com um `DragTarget` em volta do canvas: com `on_pan_update`, um movimento lento movia o componente. Detalhes em `specs/2026-12-26-canvas-look-design.md`.
61. **Preview** (0.4): `preview.py` monta a classe `Form` do runtime a partir do documento aberto, com `handler` devolvendo `None`, então nenhum método roda. Usa um segundo `CanvasView`, e mudar o tamanho só altera a moldura. O Flutter esquece o zoom do que sai da tela, por isso a área de design o guarda (`keep`) e o repõe. Detalhes em `specs/2026-12-26-preview-design.md`.
62. **Eventos e métodos em sincronia** (0.4): `designer/code.py` acha com o parso os `def` e `self.<nome>` da classe do formulário (`plan_rename`), e `studio/code_sync.py` pergunta, muda o código (aba aberta ou disco) e só depois o formulário. O passo de undo guarda os nomes trocados, para desfazer no código também; comparar os dois documentos confundiria uma troca de método com uma renomeação. O editor recebe trocas por posição (`edit_text`), em UTF-16, porque substituir o texto todo perderia os breakpoints. No runtime, `ask_before_closing` liga o `prevent_close` só quando há `on_close`, e o Select não avisa de foco ao abrir o próprio menu. Detalhes em `specs/2026-12-26-events-sync-design.md`.
63. **Renomear formulários** (0.4): `designer/form_rename.py` calcula tudo antes de gravar (`plan_form_rename`) e guarda os bytes de cada arquivo para repor se algo falhar (`rename_form`). Os imports são resolvidos por caminho, a partir de `src/`, da raiz ou da pasta do arquivo, com o parso; o Jedi recusou renomear o módulo e não vê abas não salvas. O Studio salva as abas afetadas, calcula de novo pelo disco e só grava se der o mesmo. O histórico do designer é apagado, porque os passos guardam o nome antigo. Detalhes em `specs/2026-12-26-rename-forms-design.md`.
64. **Tela inicial** (0.4): `start_screen.py` ocupa a janela principal até `choose()` responder o projeto; `projects.py` cria, abre e guarda os recentes nas preferências. A janela do designer é outro `ft.run_async`, que agora só começa depois de `studio.ready`: não aparece mais vazia na abertura, e se o Studio fechar enquanto ela abre, ela mesma se destrói. Outro projeto abre num processo novo (`python -m pydei.studio <pasta>` ou `--new`).
65. **Modo de confiança** (0.4): `studio.trusted` vem de `projects.ask_trust` (preferência `trust:<pasta>`), e `env_usable` em `main_window.py` só é verdadeiro num projeto confiável: é a única trava de Run, Debug, `uv sync` e language server. Quem criar outro caminho que execute algo do projeto precisa passar por ela; `test_trust.py` falha se qualquer processo começar no modo restrito. O `main()` muda para a pasta do pacote antes de tudo, porque o Flet executa `./build/windows/*.exe` e o Windows procura `uv.exe` na pasta atual, e outro Studio abre com `python -P`.
66. **Substituir em arquivos** (0.4): cada `Match` guarda o `re.Match` com a linha inteira lida; `replace_matches` só troca se todas as linhas ainda forem iguais, senão o arquivo é pulado. Arquivo aberto muda na aba (`EditorArea.replace`), fechado grava no disco. `replaceable` tira os arquivos do designer. A busca recebe os textos não salvos por `texts` e se refaz com `EditorArea.on_text` e com o recarregar do Explorer.
67. **Sessão, janelas e mover arquivos** (0.4): `window_place.py` guarda o lugar de cada janela nas preferências; maximizar na abertura só fica se posição e tamanho forem definidos no mesmo passo, então a principal sempre os recebe. As abas ficam em `tabs:<projeto>`, gravadas a cada mudança. `files.move` move um arquivo, pasta ou formulário inteiro, e desfaz se um dos arquivos do formulário não puder ir. No Flet, `DragTarget` ignora `expand`: quem expande é um `Container` em volta. Em testes com mouse simulado, o cursor real precisa estar sobre a mesma janela, senão o Windows cancela o arrasto.
68. **Desempenho das aplicações geradas** (0.4, RNF-019): `run()` desliga a atualização automática do Flet para o app inteiro; nenhum evento compara a página, e quem mudar um controle no runtime precisa chamar `request_update`. As atualizações são agrupadas (`updates._waiting`) e saem uma vez por controle na próxima volta do loop. `apply_prop` devolve o que atualizar: o controle, ou a caixa quando ela mudou. Ler `.control` ou `form.page` num método de evento marca o controle (`updates.reach`), que é atualizado no fim do método e, no loop, antes envia o que estava na fila; por isso o código do runtime usa `_control` e `_page`. As linhas da `Table` são uma lista isolada: só são comparadas em `list.update()`. O Core não importa o Pydantic, e um formulário tem no máximo 100 níveis. `test_performance.py` usa uma sessão real do Flet sem janela
69. **Desempenho do designer** (0.4, RNF-002 e RNF-003): cada componente tem um `_Slot`, um `Container` isolado que o Flet só compara quando ele mesmo é atualizado, guardado por id em `drawn` com as chaves do que o desenhou (`body_key`, `trim_key`). Quem usar um dado novo no desenho precisa pô-lo na chave, senão a tela fica velha. Os eventos leem o componente em `places`, porque um desfazer troca todos os `Node`. Quem perde um filho é atualizado antes de quem o recebe: o Flet esquece os controles que saem, mesmo os que acabaram de entrar em outro lugar. `test_designer_performance.py` compara sequências aleatórias com o desenho feito do zero. Os testes com janela real (`test_interface.py`) rodam com `PYDEI_UI_TESTS=1`
70. **Projeto padrão** (0.4): os arquivos ficam em `pydei/designer/templates/standard/`, com o final `.tmpl` para o pytest, o ruff e a cobertura não os lerem como código nosso, e são MIT-0. Só `{{name}}` é trocado. `db/models/__init__.py` importa todos os arquivos da pasta: um modelo esquecido daria uma migration vazia, sem erro. As migrations usam uma conexão própria, sem a checagem de chaves estrangeiras, porque o SQLite recria a tabela para alterá-la e apagaria as linhas ligadas a ela. `run_sync` passa ao Console cada linha do uv; o erro continua no `SyncError`
71. **Projeto customizado** (0.4): `pydei/designer/libraries.py` tem a lista `LIBRARIES` e monta os arquivos. Nos `.tmpl`, um trecho entre `{{if chave}}` e `{{end}}` só fica com a biblioteca marcada; não há um dentro de outro. Uma biblioteca nova entra em `LIBRARIES` e ganha `library_<chave>` e `library_<chave>_text` em `strings.py`; se tiver arquivos próprios, também entra em `_ONLY_WITH`. O teste monta todas as combinações possíveis e confere os imports
72. **Configuração do projeto** (0.4): `environment.set_texts` grava textos em qualquer tabela do `pyproject.toml` e recusa a mudança se o TOML relido não for o esperado. As bibliotecas passam por `uv add`/`uv remove` com `--frozen`, que só editam o arquivo; o `uv` tira o BOM e o CRLF, então `edit_libraries` os repõe e devolve a função que desfaz tudo. Quem instala é o `prepare_env` de sempre, com `can_recreate=False`. `libraries.needs` não vale nessa tela: a dependência é do código pronto, que ela não cria. O Pillow converte o ícone no Studio e só é importado nessa hora.
73. **DatePicker** (0.4): o tipo `Date` do registro é um texto ISO, conferido por `_check_date`; `components.py` converte de e para `datetime.date`. `DateField` herda de `TypedField` (item 74), que guarda o texto digitado; a data é calculada dele. O `on_change` do Flet, a cada tecla, não é usado: `settle()` roda no Enter, ao sair do campo e ao escolher no calendário. `dates.region()` lê o `sShortDate` e o `LocaleName` do registro do Windows uma vez. O calendário devolve a meia-noite local em UTC, por isso `chosen_date` volta ao fuso local antes de tirar a data. A tecla Esc chega à página com o calendário ainda aberto, e o `dialog.on_key` a ignora nesse caso. Um `label` vazio vai como `None` ao Flet, porque `""` esconde o `hint`.
74. **NumberField** (0.4): o tipo `Number` do registro é um texto com ponto. `typed_field.TypedField` (sobre `ft.TextField`) tem o que ele divide com o DatePicker: `typed`, `valid`, limites, `settle()` e os eventos; cada um só diz como ler, escrever e dar um exemplo. `numbers.rounded` usa um contexto de 1000 dígitos, porque o padrão do `decimal` para em 28. O renderizador aplica `decimals` e `thousands` antes do `value`, senão um valor com três casas perderia uma. O `InputFilter` do Flet compara o texto inteiro com a expressão, e não cada tecla, por isso ela vai de `^` a `$`.
75. **Máscara** (0.4): todo TextField é um `mask_edit.MaskEdit`, porque o código pode atribuir `mask` depois. O `on_change` dele só é ligado quando há uma máscara; sem ela, o campo não pede eventos a mais. `_format` só reescreve o texto se ele cresceu no fim, comparando com o da tecla anterior: assim não depende da posição do cursor, que o Flet só informa com outro evento. O Enter clica o botão padrão por `on_enter`, e não mais por um `on_submit` posto pelo formulário.
76. **Select com valor e busca** (0.4): o Flet só aceita textos como chave, então `SelectField` guarda o valor de cada chave; a de um valor que não é texto é o número da opção depois de um caractere de uso privado. `table.focused` recebe as teclas também do `SearchField` e da `SearchWindow`: quem tem o foco responde a `press(key)`. Abrir a janela não conta como sair do campo, como no menu. O Preview repassa as teclas ao `dialog.on_key` do runtime, como no aplicativo. Nenhum controle pode ter um atributo `_values`: é interno do Flet, e trocá-lo apaga os eventos.
77. **Table como lista** (0.4): `TableView.order` é a ordem na tela, e `shown`, a página; `_lines` guarda só os controles da página, pelo número da linha, e ordenar os muda de lugar em vez de criá-los. As caixas são ícones, mais leves que `ft.Checkbox`. A rolagem horizontal é uma `Row` em volta do cabeçalho e da lista, ligada só quando as colunas não cabem; ligá-la refaz a lista no Flutter, que volta ao começo. O campo das teclas fica fora dela, senão o foco a rolaria de volta. `updates.flush()` envia as linhas novas antes de rolar até uma delas.
78. **Telas na mesma janela** (0.4): `runtime/screens.py` guarda as raízes (a janela e os diálogos abertos) e, a cada mudança de área, aba ou `visible`, recalcula pelo documento quais formulários estão à vista; quem entrou recebe os eventos. A classe da tela escolhida vem de `import_module` no pacote de quem a mostra. As telas já mostradas ficam em referências fracas, e um `gc.collect()` antes de perguntar descarta as que o código não guardou, porque um formulário e seus componentes se referenciam em ciclo. `Form.load_event` saiu. Um controle que volta à tela é refeito pelo Flutter: a `TableView` pede de novo a posição de rolagem quando recebe o tamanho.
79. **Menus** (0.4): o ContextMenu é um `AlertDialog` sem fundo, posto no ponto do clique (`runtime/menus.py`), porque o do Flet não tem submenu e fica embaixo de um diálogo. O texto do atalho vai no conteúdo do item, já que o `trailing` do `MenuItemButton` não aparece, e a largura dos itens é estimada pelo número de letras. Um `SubmenuButton` só fica desabilitado sem itens, e um `MenuItemButton` sem `on_click` parece desabilitado: o runtime tira os itens de um e dá um clique vazio ao outro. As teclas chegam pela página mesmo com o foco num campo; por isso Insert e Delete só valem com o foco numa Table. `menus.opened` faz o Esc que fecha um menu não clicar no botão cancelar.
80. **Janelas de arquivo** (0.4): `runtime/files.py` abre as do Flet com `page.run_task`, porque um `FilePicker` precisa do contexto da página e o código do usuário pode estar em qualquer thread. Uma pasta inicial que não existe é descartada: com ela, o Flet não responde. `runtime/save_window.py` chama `GetSaveFileNameW` numa thread, com a janela do aplicativo como dona (achada pela classe do Flutter e pelo título) e a escala do monitor ligada só naquela thread, porque o `python.exe` não a declara.
81. **RadioGroup, ProgressBar e StatusBar** (0.4): as chaves das opções são as do Select (`option_keys`), porque o Flet só aceita texto. Com `horizontal`, cada `Radio` fica numa Row justa: direto numa Row com `wrap`, ele toma a largura toda. A `StatusBar` é sempre o último filho do Form (`ops._insert` a reordena), e `renderer._with_bars` a põe fora da área com margem. A `ProgressBar` tem uma caixa interna de 200, porque o Flutter recusa uma sem limite de largura numa Row. Na área de design, a barra sem fim fica parada, e o texto de cada `Radio` é desenhado ao lado dele, porque o Flet apaga o de um desabilitado.
82. **Chart** (0.4): `runtime/chart.py` é o único arquivo que importa `flet_charts`, e o renderer só o carrega quando um formulário tem um Chart. O `flet-charts` pede a versão exata do Flet, então `>=` no projeto basta: o `uv` acha a que combina. Os valores são desenhados em passos do eixo (1, 2 ou 5 vezes uma potência de 10), porque o `flet-charts` só mostra um rótulo quando o valor bate exatamente, e frações como 0,1 não batem. O tamanho na tela decide a largura das barras e quantos rótulos cabem. A pizza não tem dica no `flet-charts`: a fatia sob o mouse troca a porcentagem pelo valor. O cliente do Studio é compilado com a biblioteca (`client/pyproject.toml.in`).
83. **Fim do debugpy** (0.4): o adaptador é um processo separado que sobrevive ao app até o cliente pedir `disconnect`. O Studio pede quando recebe `terminated`, inclusive de uma execução que já foi trocada por outra.
84. **Menu Database** (0.4): o Studio lê a saída do Alembic. `check` termina com erro tanto quando há mudanças quanto quando algo falha, e só o texto `New upgrade operations detected` distingue. `heads --verbose` dá o arquivo da última migração, e `current` diz se ela está no banco.
85. **Cores no Console** (0.4): os códigos ANSI ficam guardados nas linhas e só saem ao desenhar, copiar ou procurar links. Cada linha começa sem cor, para que uma cor deixada aberta não pinte a saída seguinte. As quatro cores novas usam papéis `*_fixed` do `ColorScheme`, que nenhum controle do Material usa.
86. **Arrastar na árvore e eventos** (0.4): cada linha é um `Draggable` e um `DragTarget` do mesmo grupo da área de design, então também aceita os cartões de Components. O meio de um container é "dentro"; abaixo de um container aberto é a primeira posição dele. A lista de métodos do código é relida antes de ligar o evento, para o método novo não aparecer como ausente. `focus()` espera as mudanças pendentes chegarem à tela.
87. **Foco de quem saiu da tela** (0.4): o Flet não manda `on_blur` quando um controle é removido ou escondido. `TableView` e `SearchField` limpam o foco em `will_unmount`, e `on_key` usa `table.with_focus()`, que sobe pelos pais e ignora quem está escondido. Sem isso, o Enter de um diálogo ia também para a tabela da tela anterior.
