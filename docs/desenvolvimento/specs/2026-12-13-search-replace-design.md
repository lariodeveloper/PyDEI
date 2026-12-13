# Busca e substituição: design

Tarefa 7 de `TAREFAS02.md` (RF-015). Branch `feature/search-replace`.

## Intenção

Quem escreve um app no PyDEI precisa achar texto: no arquivo aberto (achar e trocar um nome, ir até uma linha) e no projeto inteiro (onde este handler é usado? em que form está este texto?). Na tarefa 6 o editor ganhou abas com o Monaco, que já sabe buscar e substituir dentro do arquivo. Falta dar acesso a isso pelo Studio e acrescentar a busca no projeto, como no VS Code, com que o Studio se parece.

## Objetivos

- **No arquivo aberto:** a caixa de busca do Monaco (Ctrl+F) e a de substituição (Ctrl+H), com próximo/anterior, contagem, maiúsculas, palavra inteira, regex e substituir tudo. Também ficam acessíveis pelo menu **Edit** novo (Find, Replace), que leva o foco ao editor.
- **No projeto:**
  - O painel **Search** na barra lateral abre pelo ícone de lupa ou por Ctrl+Shift+F, com o foco já na caixa de busca. Ele troca de lugar com o Explorer.
  - Opções: maiúsculas, palavra inteira e regex.
  - Os resultados vêm agrupados por arquivo, com o número da linha e o trecho da linha.
  - Clicar num resultado abre o arquivo numa aba de prévia e seleciona o trecho achado.
- A busca no projeto não trava a janela, e uma busca nova cancela a anterior.
- A lógica da busca não importa Flet e tem 100% de cobertura.

## Fora do escopo

- Substituir em vários arquivos (fica para a 0.4 em `pendencias.md`).
- Filtros de inclusão e exclusão por padrão (`*.py`, `!tests/`).
- Buscar no texto não salvo das abas: a busca lê o disco.
- Buscar dentro do `.pydeiform` pela estrutura. Ele é JSON e entra como texto, como qualquer outro arquivo.
- Atualizar os resultados sozinho quando os arquivos mudam (o usuário busca de novo).

## Antiobjetivos

- A janela trava enquanto a busca roda.
- Uma regex inválida derruba o Studio (ela deve virar uma mensagem no painel).
- Um arquivo binário, grande ou em outra codificação interrompe a busca ou mostra lixo.
- Uma ferramenta externa (executável ou Node) entra no Studio.

## Abordagens consideradas

- **Busca em Python puro em `pydei.designer` (escolhida).** Percorre o projeto com as regras do Explorer e usa o `re`. Não traz dependência, segue a regra de ferramentas embutidas em Python puro e é testável sem janela.
- **ripgrep:** muito mais rápido, mas é um executável externo, e a regra do projeto pede ferramentas em Python puro (o mesmo motivo que derrubou o Pyright).
- **Busca do Monaco nos models:** só enxerga os arquivos abertos em abas.

## Design

### Busca no projeto (`pydei.designer.search`, sem Flet, 100% de cobertura)

```python
MAX_RESULTS = 2000

class SearchError(Exception): ...          # padrão inválido; a mensagem vai para o painel

@dataclass(frozen=True)
class Match:
    path: Path        # absoluto
    line: int         # 1-based
    column: int       # 1-based, em unidades UTF-16 (como o Monaco)
    length: int       # em unidades UTF-16 (0 é possível com regex)
    text: str         # a linha, sem a quebra; cortada em volta do achado se for longa

def compile_query(query: str, case: bool, word: bool, regex: bool) -> re.Pattern[str]
def search_project(root: Path, pattern: re.Pattern[str], cancel: threading.Event | None = None,
                   limit: int = MAX_RESULTS) -> tuple[list[Match], bool]   # (resultados, truncado)
```

- **`compile_query`:**
  - Sem `regex`, o texto é escapado com `re.escape`.
  - Com `word`, o padrão fica entre `\b…\b`.
  - Sem `case`, usa `re.IGNORECASE`.
  - Usa sempre `re.MULTILINE`.
  - Consulta vazia ou regex inválida levanta `SearchError`, com a mensagem do `re` no caso da regex.
- **`search_project`:**
  - **Arquivos:** os de `list_tree(root)`, em ordem (mesmas regras do Explorer).
  - **Leitura:** cada arquivo é lido com `read_text_file`. Os que levantam `TextFileError` ou `OSError` são pulados sem aviso.
  - **Casamento:** a busca é por linha, com `pattern.finditer` em cada linha de `text.split("\n")`. Uma regex não atravessa linhas.
  - **Coluna e tamanho:** são convertidos para unidades UTF-16, como o Monaco conta. Um emoji vale 2; sem essa conversão, a seleção sairia deslocada depois dele (decisão minha).
  - **Limite:** para em `limit` resultados e devolve `truncado=True`.
  - **Cancelamento:** confere `cancel` entre arquivos e devolve o que tiver.
  - **Achado vazio:** um casamento de tamanho zero (como `^`) conta como resultado de tamanho 0.
- **Trecho:** linhas com mais de 200 caracteres são cortadas em volta do achado, com "…" nas pontas. Decisão minha, para a lista não estourar.

### Ponte com o Monaco (`pydei-editor`)

| Método | Mensagem | Efeito |
|---|---|---|
| `reveal(uri, line, column, length)` | `{"type":"reveal", ...}` | Mostra a linha no centro e seleciona o trecho. Leva o foco ao editor. `uri` desconhecido: ignorado. |
| `run_action(action_id)` | `{"type":"action", "id": ...}` | Roda uma ação do Monaco no documento ativo e leva o foco ao editor. Ação desconhecida: ignorada. |

Find usa `actions.find` e Replace usa `editor.action.startFindReplaceAction`.

### Painel de busca (`pydei.studio.search_panel`, Flet)

```
[ busca...                 ] [Aa] [ab] [.*]
3 results in 2 files                 (ou: Showing the first 2000 results)
▾ forms/main.py                          2
    12  def on_click(self, e):
    40  self.on_click = ...
▾ services/db.py                         1
     8  # on_click handlers
```

- **Disparo:** busca com Enter ou com uma pausa de 300 ms depois da última tecla (decisão minha). Uma consulta vazia ou só de espaços limpa os resultados, sem mensagem; o painel não chama `compile_query` nesse caso (decisão minha).
- **Execução:** a busca roda em `asyncio.to_thread` com um `threading.Event` de cancelamento. A busca anterior é cancelada e o resultado dela é descartado.
- **Mensagens:**
  - erro de padrão: o texto do `SearchError`, no lugar da lista;
  - nenhum resultado: "No results".
- **Lista:**
  - O caminho do arquivo é mostrado relativo à raiz, com `/`. Clicar no cabeçalho recolhe ou expande o grupo.
  - Cada linha mostra o número e o trecho, com o achado em negrito.
  - Clicar num resultado chama `await editor.open(path, preview=True)` e depois `await editor.editor.reveal(...)`.
- Se o arquivo não abrir (por exemplo, apagado depois da busca), aparece a mensagem de erro que o `open` já mostra.
- Se a aba tiver alterações não salvas, a posição pode não bater com o texto (a busca leu o disco). O `reveal` limita linha e coluna ao tamanho do documento, para nunca falhar; a seleção pode sair no lugar errado, e isso fica aceito (decisão minha).

### Integrações na janela principal

- **Barra de atividades:** ícone de lupa abaixo da pasta. Pasta e lupa escolhem qual painel aparece no lugar do Explorer. Clicar no ícone do painel já aberto esconde a barra lateral, como hoje.
- **Menu Edit** (entre File e Run): Find (Ctrl+F) e Replace (Ctrl+H) chamam `run_action`. Find in Files (Ctrl+Shift+F) abre o painel de busca. Sem aba aberta, Find e Replace não fazem nada.
- **Atalhos:**
  - Ctrl+Shift+F entra nos `shortcuts` do `CodeEditor`, porque com o foco no Monaco o Flutter não recebe a tecla. Também vai no `on_keyboard_event` da janela.
  - Ctrl+F e Ctrl+H com o foco no Monaco são do próprio Monaco.
- Os textos novos ficam em `strings.py`: `menu_edit`, `find`, `replace`, `find_in_files`, `search`, `no_results`, `results_summary`, `results_truncated`, `match_case`, `whole_word`, `use_regex`.

### Testes

- **`test_search.py` (designer):**
  - `compile_query`: texto com metacaracteres, palavra inteira, maiúsculas, regex inválida, consulta vazia.
  - `search_project`:
    - ordem dos arquivos;
    - linha e coluna 1-based;
    - pula `.venv`, os arquivos do `.gitignore`, os de mais de 1 MB e os que não são UTF-8;
    - limite com `truncado`;
    - cancelamento;
    - achado vazio;
    - linha longa cortada;
    - arquivo CRLF (a coluna não conta o `\r`);
    - linha com emoji antes do achado (coluna em UTF-16).
- **`test_control.py` (editor):** `reveal` e `run_action` postam as mensagens certas.
- **Verificação scripted no cliente real:** `reveal` seleciona o trecho (conferido com `get_selection`, só no script, ou visualmente) e `run_action("actions.find")` não quebra.
- **Verificação manual:** Ctrl+F, Ctrl+H e Ctrl+Shift+F com o foco dentro e fora do editor.

### O que fica para quem constrói

O layout fino do painel (espaçamentos, ícones das opções), a forma de destacar o achado no trecho e os nomes internos fora das interfaces acima.

## Pronto quando

- Find e Replace funcionam no arquivo aberto, pelo atalho e pelo menu Edit.
- A busca no projeto acha, lista e abre o resultado no lugar certo, sem travar a janela.
- `pydei.designer.search` tem 100% de cobertura.
- `pendencias.md` traz o que ficou para depois: substituir em vários arquivos, filtros de inclusão e exclusão, buscar no texto não salvo e atualizar os resultados sozinho.
