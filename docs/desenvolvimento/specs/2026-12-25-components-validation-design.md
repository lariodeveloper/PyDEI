# Validação técnica dos componentes e do canvas

Tarefa 1 do `TAREFAS04.md`. Requisitos: RF-004, RF-011, §7.2. Data: 2026-12-25. Situação: aprovada em 2026-12-25.

## Objetivo

Antes de construir o designer completo, confirmar como o Flet atende os dez componentes que faltam e o canvas novo. O resultado são decisões, não código de produto. Os protótipos ficaram em `spikes/components/`, que não é versionado; por isso as evidências estão aqui.

## Como foi testado

Flet 1.1.4, Windows 11, escala de tela de 125%. Cada protótipo abriu uma janela real, recebeu cliques e arrastos simulados e foi conferido por captura de tela. Nenhum gerou erro de exibição no fim. Os tempos são de uma máquina só e servem como ordem de grandeza.

## Componentes

| Componente | Controle do Flet | Resultado |
|---|---|---|
| TextArea | `TextField(multiline=True, min_lines, max_lines)` | Funciona. |
| CheckBox | `Checkbox` | Funciona. |
| Select | `Dropdown`, evento `on_select` | Funciona. |
| Image | `Image(fit, error_content)` | Funciona. O `error_content` aparece quando o arquivo não existe. |
| Grid | `ResponsiveRow(columns=N)`, com `col` em cada filho | As linhas têm a altura do conteúdo, e um filho pode ocupar várias colunas. `col={"xs": 12, "md": 4}` também funciona. O `GridView` foi descartado: exige proporção fixa e altura limitada. |
| Stack | `Stack`, com `left`, `top`, `right` e `bottom` em cada filho | Funciona. |
| ScrollView | `Column` ou `Row` com `scroll` | Funciona, e o arrasto dentro dela também. |
| TabView | `Tabs` com `TabBar` e um `Container`, cujo conteúdo é trocado no `on_change` | Altura do conteúdo, qualquer aba por `selected_index`, abas novas em tempo de execução. O `TabBarView` foi descartado: exige altura limitada. |
| Table | `DataTable(build_rows_on_demand=True)` | Funciona, com `on_select_change` por linha. Tempos abaixo. |
| Dialog | `AlertDialog`, aberto por `page.show_dialog` | O resultado volta a quem abriu, em `async def` (um `Future`) e em `def` (a thread de trabalho espera por `run_coroutine_threadsafe`, sem travar a janela). Um diálogo sobre outro e fechar clicando fora funcionam. |

Tempo até a tabela aparecer:

| Linhas | `DataTable` sob demanda | `DataTable` comum | `ListView` de `Row` |
|---|---|---|---|
| 200 | 0,12 s | 0,15 s | 0,08 s |
| 1 000 | 0,42 s | 0,72 s | 0,31 s |
| 5 000 | 2,13 s | 3,78 s | 1,64 s |

A maior parte do tempo é o Python criando os controles, então trocar o `DataTable` por uma lista ganha pouco e perde o cabeçalho e a seleção prontos.

### Propriedades comuns

- Largura, altura, mínimos e máximos, margem, dica, `visible` e opacidade já existem em todos os controles de layout do Flet.
- Cor de fundo e *padding* precisam de um `Container` em volta: o `bgcolor` do `Text` pinta só as letras e ignora a largura.
- `semantics_label` existe em `Text`, `Checkbox`, `Image` e `AlertDialog`. Para os outros, o `ft.Semantics` envolve o controle.

## Canvas

| Pergunta | Resultado |
|---|---|
| O designer pode ficar igual ao app? | Sim. Sem as faixas de 16 px, com a marcação sobreposta, cinco layouts (expandir, esticar, quebra de linha, aninhado e rolagem) deram imagens idênticas às do app. |
| Onde o componente vai entrar | O `DragTarget` de cada filho informa a posição; com o tamanho dado por `on_size_change`, a metade do componente decide antes ou depois. Vale o alvo mais interno. |
| Stack | O componente cai no ponto do mouse, em 1x e 1,5x. |
| TabView | Clicar numa aba no canvas mostra a página dela, e soltar ali funciona (testado na terceira aba). |
| Diálogo desenhado no canvas | Um `Card` com a aparência do diálogo recebe componentes como qualquer container. |
| Zoom e pan | O `InteractiveViewer` funciona com arrastar em 0,5x, 1x, 1,5x e 2x e depois de um pan. Arrastar o fundo move a vista; arrastar um componente move o componente. |
| Contorno, etiqueta e alças | Sobrepostos, não mudam o layout. As alças só recebem o mouse dentro dos limites do componente. O ajuste de tamanho acompanha o mouse em 1x e 2x, menos os 2 a 4 px que o Flutter gasta para reconhecer o gesto. |
| Tema do app em desenho | Um `Container` com `theme` e `theme_mode` fica claro ou escuro sem seguir o Windows, e os dois podem aparecer lado a lado. |
| Paleta com rolagem | Arrastar de uma `ListView` com 40 itens funciona, também depois de rolar. A paleta atual já é uma `ListView`: o impedimento registrado na 0.1 não existe mais. |

Cuidados para a implementação:

- O `local_position` do `DragTarget` é o canto do item arrastado, **não o mouse**. O ponto do mouse é esse valor mais a posição em que o item foi pego, dividida pelo zoom. Ela vem do `on_enter` e do `on_hover` de um `GestureDetector` no item.
- No espaço entre dois filhos, quem recebe é o container: usar o último filho apontado. Entrar direto no container significa "no fim".
- Um container vazio continua precisando de um tamanho mínimo com "drop here", e só nesse caso o designer difere do app.
- A imagem arrastada precisa de um `Card` ou outro `Material` em volta, como hoje.

### Desempenho

| Componentes | Refazer tudo | Mudar um só |
|---|---|---|
| 40 | cerca de 45 ms | cerca de 25 ms |
| 200 | cerca de 160 ms | cerca de 25 ms |

Os valores incluem a captura de tela usada para medir. Quase todos os 25 ms são dela.

## Abordagens

**Inserção no canvas**

- **A (escolhida): indicador sobreposto.** O designer fica igual ao app e serve a todos os containers. Exige calcular a posição.
- **B: manter as faixas entre os filhos.** Mais simples, mas desloca o layout e não serve para Grid, Stack e abas.

**Dialog**

- **A (escolhida): um formulário próprio.** Tem os três arquivos e é aberto com algo como `await ConfirmDialog().show()`. Usa o mesmo designer, a mesma geração de código e os mesmos eventos, e serve a vários formulários. Custa mais arquivos.
- **B: um componente dentro do formulário.** Menos arquivos, mas o designer precisa de uma área à parte para o que não aparece na tela, e o diálogo fica preso a um formulário.

## Decisões

1. Os controles da tabela de componentes.
2. A Table desenha todas as linhas. Paginação fica como pendência.
3. O Dialog é um formulário próprio. Isso decide só a abertura de diálogos; navegar entre formulários comuns e abrir várias janelas continuam em aberto (§23.2).
4. O canvas troca as faixas de inserção por um indicador sobreposto (muda o item 7 da §13).
5. Zoom e pan pelo `InteractiveViewer`, e marcações sobrepostas, com as alças dentro do componente.
6. O tema do app no canvas é definido no `Container` do formulário.
7. Um `Container` envolve o controle só quando há cor de fundo, *padding* ou raio. **Mudou na tarefa 2:** ele existe sempre, porque o código do usuário pode definir um fundo com o app aberto.

## O que muda nas tarefas

| Tarefa | Ajuste |
|---|---|
| 2 | O tamanho e a margem vão direto no controle, e o fundo, o *padding* e o raio pedem um `Container`. Entram propriedades que dependem do container pai: colunas ocupadas no Grid e posição no Stack. |
| 8 | Inclui a troca das faixas pelo indicador sobreposto, que Grid, Stack e TabView exigem. |
| 9 | O Dialog é um formulário próprio. A Table usa `DataTable` sob demanda. |
| 10 | Fica sem a inserção, que foi para a 8. Depende também dela. A paleta já rola. |
| 16 | Parte dos tempos acima. Testes com o mouse simulado precisam do cuidado abaixo. |

**Mouse simulado:** com o cursor real fora da janela, o Windows avisa que o mouse saiu e o Flutter cancela o arrasto. A janela do teste precisa ficar embaixo do cursor real.

## Não verificado

- Roda do mouse sobre um container com rolagem dentro do canvas com zoom.
- Arrastar vários componentes de uma vez (tarefa 5).
- Escalas de tela diferentes de 125%.
- Leitor de tela nos componentes novos.
