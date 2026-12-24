# Ir para definição (tarefa 12)

Tarefa 12 de `TAREFAS02.md`. Requisito: RF-016. Base: `specs/2026-12-13-language-server-client-design.md` e `specs/2026-12-14-autocomplete-design.md`.

## Intenção

Quem lê ou escreve código no Studio vai de um símbolo à definição dele, em qualquer arquivo, e volta para onde estava.

**Pronto quando:** F12 sobre um símbolo leva à definição, inclusive em outro arquivo, e Alt+← volta.

## Decisões

Aprovadas pelo usuário em 24/12/2026:

- F12, Ctrl+clique e Peek usam o `registerDefinitionProvider` do Monaco.
- A resposta leva também o texto do arquivo de destino (abordagem A).
- O destino abre em aba de prévia, com o símbolo selecionado.
- Arquivos fora do projeto e do `.venv` do projeto abrem somente leitura e não são abertos no language server, para não encher a aba Problems. O F12 funciona dentro deles, porque o `pylsp` lê o arquivo do disco.
- Cada salto guarda a origem; Alt+← volta um salto por vez e reabre a aba fechada.

**Pergunta da tarefa:** ir do `.pydeiform` ao método do evento já foi feito na tarefa 8 (duplo clique no componente e "Open" no Inspector).

## Abordagens

- **A. Enviar posição e texto do destino (escolhida).** O Monaco só sublinha no Ctrl+hover e só mostra o Peek de arquivos carregados nele. Custo: o texto vai ao editor em cada consulta a um arquivo fechado.
- **B. Enviar só a posição.** `self.status` não ficaria sublinhado com o `_ui.py` fechado, que é o caso mais comum.
- **C. Atalho próprio, sem o provedor do Monaco.** Perde o Ctrl+clique e o Peek nativos.

## Medições (`pylsp` real)

| Símbolo | Resultado |
|---|---|
| `FUI` no `import` e na classe | `f_ui.py`, 1,1 a 1,6 s nos primeiros pedidos |
| `self.status` | `f_ui.py`, 56 ms |
| `self.go()` | o próprio arquivo, 11 ms |
| `os.path.join`, `Path`, `json` | biblioteca padrão, 15 a 161 ms |
| `str`, `len`, `print` | `builtins.pyi` do typeshed que vem com o Jedi, 2 ms |
| `self.status.value` | vazio: o Jedi não acha a definição das propriedades dos componentes |

O `pylsp` devolve o drive em minúscula (`file:///c:/`), e as abas usam `C:`. Por isso o Studio normaliza o caminho com `resolve()` antes de responder.

## Desenho

### Editor

- **Provedor:** posta `definition {id, uri, line, character}` (base 0) e espera um `answer` com `[{uri, range, text}]`. `text` é `null` quando o documento está aberto no editor ou não pode ser lido.
- **Destinos fechados:** viram *models* auxiliares, com uri `file:`. São reaproveitados e têm o texto atualizado a cada resposta. Não geram eventos `edit` nem `change`.
- **`registerEditorOpener`:** posta `goto {from: {uri, line, column}, to: {uri, line, column, length}}` (base 1). `length` é o tamanho da palavra no destino, ou 0.
- **Dart:** repassa `definition` e `goto`. O cliente precisa ser recompilado.
- **`language_for`:** `.pyi` é Python.

### Studio (`EditorArea`)

- **`root`:** a raiz do projeto. Um arquivo fora dela, ou dentro de `<root>/.venv`, é de biblioteca.
- **`_on_definition`:** pergunta `textDocument/definition` com o prazo do autocomplete. Responde `[]` em erro, prazo estourado, servidor parado ou arquivo que não é Python.
- **`_on_goto`:** abre e seleciona o destino. Só guarda a origem se o destino abriu.
- **`go_back`:** retira o último salto e vai até ele. Sem histórico, não faz nada. Guarda até 100 saltos.
- **Alt+←:** atalho do editor e do teclado da janela principal.

## Testes

- `CodeEditor`: eventos declarados; `.pyi` como Python.
- `EditorArea` com o servidor falso: resposta com texto e sem texto, falhas, salto, volta, somente leitura e nada enviado ao servidor para bibliotecas.
- `LanguageServer` com o `pylsp` real: `self.status` leva ao `_ui.py`.
- Cliente real: F12 no mesmo arquivo, em outro arquivo e numa biblioteca; Alt+←; Ctrl+hover num arquivo fechado.

## Fora do escopo

- Alt+→ (avançar) e histórico de outras navegações (Problems, busca, troca de aba).
- Definição das propriedades dos componentes.
- Acompanhar renomeações e edições nas posições guardadas.
