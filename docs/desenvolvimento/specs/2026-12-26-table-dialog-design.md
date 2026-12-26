# Table e Dialog (tarefa 9 da 0.4)

Requisitos: RF-011, §9, §23.1. Data: 2026-12-26. Situação: aprovada em 2026-12-26.

## Objetivo

Um cadastro lista registros numa tabela e edita um deles num diálogo, sem usar o Flet diretamente.

## Decisões

- **A Table não usa o `DataTable`.** Nele o cabeçalho rola junto com as linhas. Ela é um cabeçalho fixo sobre uma `ListView` de linhas da mesma altura. Muda a decisão da tarefa 1. Tempo até aparecer: 0,6 s com 1 000 linhas e 2,6 s com 5 000.
- **O diálogo é um tipo de raiz novo, `Dialog`**, com a classe `Dialog(Form)` no runtime. Uma raiz nunca é filha de outro componente.
- **Dados entram pelos campos da instância e saem pelo retorno de `show()`.**

## Table

| Propriedade | Padrão | |
|---|---|---|
| `columns` | vazio | lista de `title`, `width` (vazio divide a sobra) e `align` (`start`, `center`, `end`) |
| `height` | 240 | a lista precisa de um limite |
| `disabled`, `autofocus`, `tooltip` e as da caixa | | como nos outros |

Só pelo código:

- `rows`: lista de listas. Vira tupla; para mudar, atribui-se a lista inteira. Cada valor é mostrado com `str`, e `None` fica vazio. Uma linha com mais valores que colunas é erro; com menos, o resto fica vazio.
- `selected_index`: número da linha ou `None`. Atribuir rola até a linha e não chama `on_select`. Trocar `rows` mantém a seleção, se a linha ainda existe.

Eventos, com o número da linha em `event.data`: `on_select` (o usuário mudou a linha) e `on_open` (duplo clique ou Enter).

**Teclado:** um campo invisível é a única parada do Tab. Setas, Home, End, Page Up e Page Down mudam a linha, e a borda mostra o foco.

**Designer:** o Inspector abre uma caixa com uma linha por coluna (adicionar, apagar, subir, descer). O canvas mostra o cabeçalho e três linhas de exemplo. Sem largura, dentro de uma Row, mostra o que fazer, como o Grid.

## Dialog

**Raiz:** `title`, `width` (400, mínimo 280), `height` (automática), `bgcolor`, evento `on_load`. O runtime desenha a caixa inteira, com o título, num `AlertDialog` sem partes próprias, e o canvas desenha a mesma caixa.

- Sem `height`, a caixa tem a altura do conteúdo, e rola se passar da janela. O `expand` dos filhos diretos só vale com `height`.
- **File > New Dialog** cria os três arquivos, com uma `column1` e uma `row1` com `ok_button` e `cancel_button`.

**Abrir e fechar:**

- `show()` nos eventos `def`; `await show_async()` nos `async def`. `show()` na thread da tela é um erro que explica a troca.
- `close(result=None)` fecha e devolve qualquer valor. Os campos continuam legíveis, e o mesmo objeto pode ser aberto de novo.
- `show`, `show_async` e `close` são nomes reservados só num Dialog.
- Clicar fora não fecha.

**Button**, três propriedades:

| Propriedade | |
|---|---|
| `default` | o Enter num TextField sem `on_submit` o clica |
| `cancel` | o Esc o clica |
| `result` | num Dialog, fecha com esse texto depois do `on_click`. Se o `on_click` falhar, não fecha |

- `default` e `cancel` valem também num Form. Com dois botões iguais, vale o primeiro. Um botão escondido ou desabilitado, ou dentro de um container assim, não é clicado.
- Um botão `cancel` sem `result` e sem `on_click` fecha com `None`. Sem botão `cancel`, o Esc fecha com `None`.
- O Esc que fecha o menu de um Select não chega ao diálogo. O Flet avisa a abertura do menu com `click` e `blur`, e o fechamento com `focus`, depois do Esc.
- Se nenhum componente tem `autofocus`, o foco inicial é o primeiro campo ou, sem campos, o botão `default`.

## Mensagens

`show_message(text, title="")` e `confirm(text, title="") -> bool`, com `show_message_async` e `confirm_async`, exportadas por `pydei.runtime`. Botões: OK; OK e Cancel. Esc é Cancel.

## Limites, em `docs/pendencias.md`

Ordenar pelo cabeçalho, seleção múltipla, edição na célula, botões ou imagens nas células, paginação, título do diálogo pelo código, textos dos botões das mensagens, Table no leitor de tela.

## Testes

Unidade em cada pacote. No Studio e num app reais: a condição da tarefa, o teclado, o Select dentro do diálogo e a imagem do diálogo no canvas comparada com a do app.
