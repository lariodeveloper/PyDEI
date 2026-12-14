# Diagnósticos (tarefa 10)

Tarefa 10 de `TAREFAS02.md`. Requisitos: RF-016, RNF-005 (diagnósticos até 1 s depois do fim da digitação, §19.4). Base: o cliente do language server da tarefa 9 (`specs/2026-12-13-language-server-client-design.md`).

## Intenção

Ao digitar num `.py`, a pessoa vê os erros e avisos do pyflakes no editor: sublinhado, régua, minimapa e a mensagem ao passar o mouse, todos nativos do Monaco. Ela vê também quantos problemas cada aba tem e uma lista dos problemas dos arquivos abertos, de onde vai direto para a linha.

**Pronto quando:** um erro de sintaxe ou um nome indefinido aparece em até 1 s e some quando é corrigido.

## Decisões do usuário

- **Onde aparecem os problemas.** O usuário escolheu a B, entre três opções:
  - A: só no arquivo;
  - **B: no arquivo e numa aba Problems com os arquivos abertos;**
  - C: Problems com o projeto inteiro, rodando o pyflakes em todos os arquivos.
- **O `pylsp` só analisa os documentos abertos.** Por isso a C exigiria um segundo analisador, e ficou de fora.
- **Os `_ui.py` gerados recebem diagnósticos como qualquer arquivo.** Num projeto gerado, o pyflakes não acusa nada neles, então um problema ali aponta erro do gerador.

## Medições feitas na brainstorming

- O `pylsp` 1.15 com o pyflakes publica os diagnósticos cerca de 0,51 s depois da última edição, porque espera 0,5 s antes de analisar. Isso valeu para o `didOpen`, para o `didChange` com erro de sintaxe e para o `didChange` que corrige o erro (lista vazia).
- **Severidades:** erro de sintaxe e nome indefinido chegam como 1 (erro); import sem uso chega como 2 (aviso). O `source` é `pyflakes`.

## Desenho

### Dependência

- `pydei-studio` passa a depender de `python-lsp-server[pyflakes]>=1.15`, no lugar de `python-lsp-server>=1.15`. O extra fixa uma versão do pyflakes compatível com o `pylsp`. O pyflakes é MIT e Python puro.

### `pydei.studio.problems` (sem Flet)

```python
@dataclass(frozen=True)
class Problem:
    path: Path
    line: int        # base 0, como no LSP
    column: int      # base 0, UTF-16
    end_line: int
    end_column: int
    severity: int    # 1 erro, 2 aviso, 3 informação, 4 dica (LSP)
    message: str

class Problems:
    def set(self, uri: str, diagnostics: list[dict]) -> bool: ...  # True se mudou
    def clear(self, uri: str | None = None) -> bool: ...  # None limpa tudo
    def of(self, uri: str) -> list[Problem]: ...
    def counts(self, uri: str) -> tuple[int, int]: ...  # (erros, avisos e o resto)
    def all(self) -> list[Problem]: ...  # por caminho, linha, coluna
```

- Converte o `uri` em caminho com `Path(url2pathname(urlparse(uri).path))`. Isso precisa bater com `Path.as_uri()` do editor no Windows.
- Diagnóstico sem `severity` conta como erro, que é o padrão do LSP.

### Do servidor para a tela

- **Entrada:** o `on_notification` do `LanguageServer` só trata `textDocument/publishDiagnostics` e ignora o resto, inclusive os pedidos do servidor que hoje chegam ali.
- **Passagem ao Flet:** a chamada chega na thread de leitura e é levada ao loop do Flet com `page.run_task` (ou `loop.call_soon_threadsafe`). Lá, a atualização:
  1. grava os diagnósticos em `Problems`;
  2. chama `editor.set_markers(uri, ...)`;
  3. redesenha as abas e a aba Problems.
- **Quando limpar:**
  - **Aba fechada ou arquivo apagado:** limpa os diagnósticos daquele arquivo. O modelo do Monaco é descartado, e as marcas vão junto.
  - **Arquivo renomeado:** limpa o uri antigo. O servidor publica o novo depois do `didOpen`.
  - **Servidor parado, caído ou abandonado:** limpa tudo. O `LanguageServer` ganha o aviso `on_reset()`, chamado nesses três casos. Quando ele reabre os documentos, os diagnósticos voltam.
- **Versão antiga:** um `publishDiagnostics` de documento que não está aberto numa aba é ignorado.

### Editor (`pydei-editor`)

- **`CodeEditor.set_markers(uri: str, markers: list[dict]) -> None`:** posta `{type: 'markers', uri, markers}`. Cada marcador tem o formato LSP `{range, severity, message, source}`.
- **`index.html`:**
  - chama `monaco.editor.setModelMarkers(docs[uri].model, 'pydei', ...)`;
  - converte as posições para base 1;
  - mapeia a severidade: 1 → `MarkerSeverity.Error`, 2 → `Warning`, 3 → `Info`, 4 → `Hint`;
  - ignora uris que não conhece.
- A mensagem passa pelo canal genérico `post`, sem mudança no Dart nem recompilação do cliente.

### Abas do editor

- Depois do nome do arquivo, a aba mostra o total de problemas: erros mais avisos e o resto.
- **Cor do número:** `ERROR` se houver ao menos um erro; senão, a cor de aviso do tema, `SECONDARY` (o dourado). Sem problemas, nada aparece.
- **Tooltip da aba:** "2 errors, 1 warning".

### Aba Problems (`bottom_panel.py`)

- É a segunda aba do painel de baixo, depois do Console, com o rótulo `Problems (N)`, ou só `Problems` quando N é 0.
- **Cada linha:**
  - ícone da severidade: `ERROR_OUTLINE` na cor `ERROR`, ou `WARNING_AMBER` em `SECONDARY` para o resto;
  - a mensagem;
  - `arquivo:linha` em cor suave, com o caminho relativo ao projeto e a linha em base 1.
- **Clique numa linha:**
  - abre o arquivo como aba fixa;
  - chama `editor.reveal(uri, line + 1, column + 1, length)`, como faz a busca;
  - o `length` vem do intervalo quando ele cabe numa linha, e vale 1 quando não cabe.
- **Sem problemas:** mostra "No problems in open files".
- **Botão de limpar:** continua limpando só o Console. Fica escondido na aba Problems.
- **Strings novas em `strings.py`:**
  - `problems` ("Problems");
  - `problems_count` ("Problems ({count})");
  - `no_problems` ("No problems in open files");
  - `problem_summary` ("{errors} errors, {warnings} warnings"), com singular e plural resolvidos numa função pequena.

## Desempenho (RNF-005, §19.4)

- **Teste automatizado com o `pylsp` real** (`test_diagnostics_latency`):
  1. abre um documento;
  2. faz 20 edições alternadas (introduz um nome indefinido, depois corrige), uma a cada 1,2 s;
  3. mede o tempo de cada `change()` até chegar um `publishDiagnostics` com o resultado esperado.
  - **Exigência:** 95% das medidas em até 1 s.
- **Fora da medida:** a passagem ao loop do Flet e o desenho do Monaco (dezenas de milissegundos). Eles entram na verificação manual, com cronômetro na tela.

## Testes

- **`Problems`:**
  - `set` e `clear` (de um arquivo e de todos);
  - `counts` com severidades mistas e ausentes;
  - a ordem de `all()`;
  - conversão de uri com espaço e acento.
- **`LanguageServer`:** `on_reset` é chamado no `stop()`, na queda e na desistência. Usa o servidor falso, que ganha o modo de publicar diagnósticos quando recebe `test/publish`.
- **`CodeEditor.set_markers`:** posta a mensagem certa, no padrão de `test_control.py`.
- **`EditorArea` e Problems:**
  - com um `publishDiagnostics` falso, a aba mostra o contador;
  - a lista mostra a linha;
  - o clique chama `open` e `reveal` com a posição em base 1;
  - fechar a aba limpa os dois.
- **Verificação manual:**
  - digitar `print(x)` e ver o sublinhado em até 1 s;
  - conferir o contador na aba e a lista em Problems;
  - corrigir e ver tudo sumir;
  - clicar na lista e cair na linha;
  - fechar a aba e ver a lista esvaziar;
  - matar o `pylsp` e ver as marcas sumirem e voltarem.

## Fica para depois

- Problemas de arquivos fechados (opção C).
- Configurar ou desligar regras do pyflakes.
- **Pendências da tarefa 9 (vão para a tarefa 11, a primeira que faz pedidos ao Jedi):**
  - parar o `pylsp` antes do sync;
  - prazo nos pedidos;
  - `initialize` que responde erro.
