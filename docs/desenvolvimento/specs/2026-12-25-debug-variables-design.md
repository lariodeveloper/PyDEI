# Call stack e variáveis (0.3, tarefa 5)

RF-018. Usa a pausa e os botões da tarefa 4.

## Objetivo

Com o app pausado, ver onde ele está e o valor das variáveis.

## Abordagens

- **Lugar:** aba Debug no painel inferior (**escolhida**), onde os valores cabem; barra lateral, estreita e no lugar do Explorer; pilha na lateral e variáveis embaixo, que ocupa os dois lados.
- **Componentes legíveis:** `__repr__` e `__dir__` no runtime (**escolhida**), que também melhoram o `print`; regra no Studio, que deixa o `print` ilegível.

## O que o debugpy entrega (medido no `examples/notes`)

- A pilha só tem código do usuário, por causa do `justMyCode` e das `rules`.
- As variáveis chegam em cerca de 10 ms. Listas e dicionários grandes já vêm resumidos; textos vêm inteiros.
- `variablePresentation`, no `attach`, esconde os itens internos do Python.
- Os filhos de um objeto seguem o `dir()` dele.

## Comportamento

- **Abertura:** a aba aparece quando o app para, mas não a cada passo: quem foi ao Console no meio do passo a passo continua nele. Iniciar o app volta ao Console.
- **Pilha:** o clique num nível abre o arquivo na linha e mostra as variáveis dele. O destaque continua na linha em que o app parou.
- **Variáveis:** Locals aberto, Globals fechado. Os filhos carregam ao expandir, e o que foi aberto continua aberto na próxima parada.
- **Escondidos:** itens internos, métodos, módulos e o `len()` do debugpy.
- **Valores longos:** cortados na linha, com um botão que mostra o texto completo e selecionável.
- **Componentes:** `TextField(name='note_field', value='Buy milk')`: o nome e as propriedades diferentes do padrão. Ao expandir, o nome e todas as propriedades. O valor de um campo de senha não aparece no `repr`, que vai parar em logs.
- **Mouse sobre o código, na pausa:** nomes e atributos (`self.note_field.value`), avaliados no nível escolhido da pilha. Chamadas e índices não são avaliados.
- **Ao continuar ou encerrar:** a aba se esvazia.

## Partes

- `pydei.studio.debug_panel.DebugPanel(ask, on_frame, on_text)`: a aba. `show(thread_id)`, `clear()`, `evaluate(expression)`.
- `DebugControls.panel` liga a aba às pausas. `BottomPanel` ganha a terceira aba.
- `CodeEditor.on_hover` {"id", "expression"}, respondido por `answer`. `EditorArea.on_evaluate`.
- `Component.__repr__` e `Component.__dir__` no runtime.

## Fora do escopo

Alterar valores, watch, avaliar expressões e lista de threads.
