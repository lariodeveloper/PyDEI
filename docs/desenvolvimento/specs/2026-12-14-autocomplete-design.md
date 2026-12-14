# Autocomplete (tarefa 11)

Tarefa 11 de `TAREFAS02.md`. Requisitos: RF-016, RNF-004 (até 500 ms em 95% das solicitações, §19.4), §12 (documentação contextual). Base: o cliente do language server (`specs/2026-12-13-language-server-client-design.md`) e os diagnósticos (`specs/2026-12-13-diagnostics-design.md`).

## Intenção

Ao escrever código, o editor sugere nomes vindos do Jedi. Num formulário, `self.` lista os componentes, e `self.status.` lista as propriedades do componente. O item selecionado mostra o tipo e a documentação.

**Pronto quando:** `self.` num formulário lista os componentes e `self.status.` lista as propriedades, dentro da meta de tempo.

## Decisões do usuário

- **A lista abre sozinha enquanto se digita (opção A):** ao digitar `.` e ao começar um nome, que é o padrão do Monaco, e também com Ctrl+Espaço. A opção B, só com `.` e Ctrl+Espaço, foi recusada.
- **O item selecionado mostra tipo e documentação**, por meio de `completionItem/resolve`.

## Medições feitas na brainstorming

As medições usaram o formulário `main_window` de um projeto gerado, com o `.venv` do projeto como ambiente do Jedi.

| Pedido | Tempo | Resultado |
|---|---|---|
| Primeiro pedido | 2,3 s (de novo, numa segunda execução: 1,2 s) | O Jedi abre o Python do projeto |
| `self.` (aquecido) | 87 ms | 41 itens, com os componentes `async_button`, `column1`, `status` etc. |
| `self.status.` (aquecido) | 75 a 82 ms | 33 itens: `bold`, `value`, `size` etc. |
| `self.text_field1.va` | 34 ms | `value` |

- **Formato dos itens:** `label`, `kind`, `sortText`, `insertText` e `data`. Os métodos chegam com parâmetros (`handler(name)`); o `insertTextFormat` diz se é snippet.
- **`completionItem/resolve`:** devolve `detail`, por exemplo `pydei.runtime.components.Label`, e `documentation` em markdown. A documentação vem vazia nas propriedades dos componentes PyDEI, que ainda não têm docstring.

## Desenho

### Editor (`pydei-editor`; muda o Dart, recompilar o cliente)

- **`index.html`:**
  - `monaco.languages.registerCompletionItemProvider('python', {triggerCharacters: ['.'], provideCompletionItems, resolveCompletionItem})`.
  - **`provideCompletionItems(model, position, context, token)`:**
    - gera um `id`;
    - posta `{type: 'complete', id, uri, line: position.lineNumber - 1, character: position.column - 1}`;
    - devolve uma Promise resolvida pela mensagem `{type: 'answer', id, result}`.
  - **Conversão de cada item LSP:**
    - `label`;
    - `kind` vindo de um mapa de `CompletionItemKind` do LSP para `monaco.languages.CompletionItemKind`;
    - `insertText` (ou `label`);
    - `insertTextRules: InsertAsSnippet` quando `insertTextFormat === 2`;
    - `sortText`, `filterText`, `detail`;
    - `range`: a palavra até o cursor (`model.getWordUntilPosition`);
    - o item LSP original guardado no item do Monaco para o resolve.
  - **`resolveCompletionItem(item, token)`:** posta `{type: 'resolve', id, item: <item LSP>}` e, ao receber o `answer`, preenche `detail` e `documentation` (`{value: markdown}`).
  - **Respostas:** uma resposta com `id` desconhecido é ignorada. Isso cobre o caso de o Monaco ter cancelado o pedido.
  - **`quickSuggestions`:** fica o padrão do Monaco (sugere em código, não em strings nem comentários).
- **Dart (`extension.dart`):** repassa `complete` e `resolve` como eventos de mesmo nome, com o JSON da mensagem.
- **`CodeEditor`:**
  - `on_complete` e `on_resolve`;
  - `async answer(id: int, result: Any) -> None`, que posta `{type: 'answer', id, result}`.
- Recompilar com `scripts/build_client.py`.

### Studio

- **`EditorArea._on_complete(e)`:**
  - se `lsp` existe e o uri é de uma aba Python, chama `lsp.request("textDocument/completion", {...})`;
  - espera com `asyncio.wait_for(asyncio.wrap_future(future), COMPLETION_TIMEOUT)`, com `COMPLETION_TIMEOUT = 5`;
  - devolve os `items` (a resposta pode ser lista ou `CompletionList`) com `editor.answer(id, items)`;
  - em erro, prazo estourado ou `ServerStopped`, responde `[]`. O editor nunca fica esperando.
- **`EditorArea._on_resolve(e)`:** chama `completionItem/resolve` com o item e responde o item resolvido. Em falha, responde o item como veio.
- **Ordem:** edições (`edit`) e pedidos (`complete`) passam pelo mesmo canal e chegam ao Python na ordem. O `change()` é síncrono no `_on_edit`, então o pedido sempre vai depois da edição que o precede.

### `LanguageServer`

- **Aquecimento:** depois de pronto, o cliente:
  1. abre um documento virtual `<root>/__pydei_warmup__.py` (não é gravado no disco) com `import os\nos.`;
  2. pede `textDocument/completion` no fim dele;
  3. fecha o documento quando a resposta chega, em caso de erro, ou quando o servidor para.
  
  Os diagnósticos desse documento são ignorados pelo Studio, porque não há aba para ele. O documento virtual não entra em `_docs`, para não ser reaberto depois de uma queda.
- **`initialize` com erro:** o cliente:
  1. chama `on_status(TEXT["lsp_gave_up"] + mensagem)`;
  2. falha os pedidos na fila com `ServerStopped`;
  3. para o processo sem reinício.

### Sync com o servidor ligado (`main_window.prepare_env`)

- O carimbo do ambiente (`_environment_stamp`, tarefa 9) é guardado quando o servidor sobe. O `LanguageServer` passa a expor `environment`.
- **Antes do `recreate`:** sempre `await to_thread(lsp.stop)`.
- **Antes de um sync comum:** só para o servidor se `pyproject.toml` ou `uv.lock` mudou desde o carimbo com que ele subiu. Nesse caso o sync pode trocar pacotes, e o processo do Jedi poderia prender arquivos `.pyd` no Windows.
- Depois do sync, o `ensure(carimbo)` sobe o servidor de novo, como hoje.

## Desempenho (RNF-004)

- **Teste com o `pylsp` real (`test_completion_latency`):**
  1. num projeto temporário com `src/forms/f_ui.py` (`class FUI(Form)` com `status: Label` e `name: TextField`) e `src/forms/f.py` (`class F(FUI)` com um método);
  2. com o Jedi apontado para `sys.executable`, que tem o `pydei.runtime`;
  3. depois do aquecimento, faz 20 pedidos alternando `self.` e `self.status.`;
  4. mede cada `request()` até a resposta e exige p95 ≤ 500 ms;
  5. confere que `status` aparece em `self.` e que `value` aparece em `self.status.`.
- **Fora da medida:** a ida e a volta pelo Monaco e pelo Dart. Elas entram na verificação manual.

## Testes

- **`CodeEditor`:** `answer` posta a mensagem certa, e `on_complete` e `on_resolve` estão declarados.
- **`EditorArea`, com um `LanguageServer` falso que devolve um `Future`:**
  - o `complete` de aba Python responde os itens;
  - o de aba que não é Python, ou sem `lsp`, responde `[]`;
  - prazo estourado (`COMPLETION_TIMEOUT` encurtado) responde `[]`;
  - `CompletionList` vira lista;
  - o `resolve` responde o item resolvido e, em falha, o item original.
- **`LanguageServer`, com o servidor falso:**
  - o aquecimento envia `didOpen`, `completion` e `didClose` do uri virtual, sem tocar `_docs`;
  - o `initialize` com erro (o falso ganha `--fail-init`) chama `on_status` com `lsp_gave_up`, e um pedido na fila falha com `ServerStopped`.
- **`main_window`:** a função pura `must_stop_before_sync(started: tuple | None, now: tuple) -> bool` decide se o servidor para antes do sync. Ela compara só `pyproject.toml` e `uv.lock`, os dois primeiros itens do carimbo.
- **Verificação manual:**
  - digitar `self.` no `main_window.py` e ver os componentes;
  - `self.status.` lista as propriedades;
  - aceitar um método insere os parâmetros como snippet;
  - o painel de documentação aparece;
  - nada aparece dentro de strings.

## Fica para depois

- Cancelar no `pylsp` (`$/cancelRequest`) os pedidos que ficaram velhos.
- Docstrings nos componentes PyDEI, para a documentação deixar de vir vazia (runtime).
- Sugestões dentro de strings e comentários.
