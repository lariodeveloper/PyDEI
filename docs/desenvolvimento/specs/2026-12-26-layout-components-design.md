# Componentes de layout (tarefa 8 da 0.4)

Requisitos: RF-004, RF-011, §9. Data: 2026-12-26. Situação: aprovada em 2026-12-26.

## Objetivo

Montar só arrastando um formulário com abas e uma grade dentro de uma delas, e vê-lo no designer igual ao app.

## Decisões

- **Não há ScrollView.** Seria outro nome para o `scroll` da Column. A Row ganha o mesmo `scroll`, na horizontal. O RF-011 muda.
- **O filho do Grid ocupa um número fixo de colunas.** Larguras por tamanho de janela (`xs`, `md`) ficam como pendência.
- **O §9 passa a aceitar a distância até as bordas de um Stack.** Outras coordenadas continuam só no futuro `Canvas`.

## Componentes

| Componente | Propriedades próprias | Cada filho ganha |
|---|---|---|
| Grid | `columns` (2), `spacing` (10), `run_spacing` (10) | `column_span` (1) |
| Stack | `width` (300) e `height` (200) têm valor inicial | `left`, `top`, `right`, `bottom` (automáticos) |
| TabView | `selected_index` (0), evento `on_change` | os filhos são sempre `Tab` |
| Tab | `label`, `spacing`, `alignment`, `horizontal_alignment`, `padding` (10), `bgcolor`, `disabled`, `scroll` | |

- **Propriedades do filho** ficam no registro do pai (`ComponentSpec.child_props`). `node_props(type, parent_type)` junta as duas listas, e é o que validação, runtime e Inspector usam. Ao mudar de container, as que o novo pai não tem são apagadas.
- **Stack com tamanho inicial:** só com filhos posicionados e sem altura, o Flutter lhe dá tamanho infinito e a tela quebra.
- **Tab e TabView só existem juntos.** `can_contain(parent, child)` decide; um arquivo que desobedece não abre.
- **TabView novo** vem com duas abas. A última aba não pode ser apagada nem levada para outro TabView.
- **`selected_index`** no código é a aba que o usuário vê. Atribuir pelo código não chama `on_change`. Um número além da última aba mostra a última.
- **Altura:** com `height`, ou com `expand` numa Column, a página ocupa a altura toda. Sem isso, tem a altura do conteúdo.

## Área de design

- **Linha sobreposta** no lugar das faixas. Contorno, seleção e linha ficam numa `Stack` em volta de cada componente, que não muda o tamanho dele. Só o container vazio tem um tamanho mínimo, com "drop here".
- **Onde entra:** a metade do componente sob o mouse, no sentido do container, decide antes ou depois. Vale o alvo mais interno.
- **Antes ou depois de um container:** uma faixa invisível de 6 px na borda dele. Sem ela, um container cheio nunca deixaria soltar ao lado dele.
- **No espaço livre de uma Column ou Row:** vale a altura (ou a esquerda) do mouse. Ao lado de um container curto, entra nele. Com `alignment`, `wrap` ou `scroll`, e no Grid, só o Flutter sabe onde cada filho está, então vale a última posição apontada.
- **O mouse** é a posição que o Flet informa (o canto do item arrastado) mais o ponto em que o item foi pego.
- **Stack:** um componente novo cai no ponto do mouse. Um que já estava ali mantém o ponto em que foi pego. Vários de uma vez mantêm a distância entre si; vindos de fora, cada um cai 20 px depois do outro. `right` e `bottom` são apagados.
- **Abas:** clicar numa a seleciona, e a aba do componente selecionado é a que aparece, também a partir da árvore. O arquivo não muda. "Add tab" fica no menu do botão direito do TabView e da Tab. Soltar no TabView põe na aba visível.
- **Tab não está na paleta** nem em "Wrap in".
- **Grid sem largura definida** (dentro de uma Row) mostra o que fazer, em vez do erro do Flet.
- **`expand` no canvas** passa a considerar `width` e `height` do container como limite, igual ao app.

## Limites

- Largura por tamanho de janela, ícone na aba, esconder ou criar abas com o app aberto, e mover com as setas no Stack.
- A barra de abas do canvas pode receber o foco pelo Tab.
- `wrap` e `scroll` juntos numa Row: vale o `wrap`.

## Testes

Unidade em cada pacote; no Studio real, a condição da tarefa: montar abas com uma grade só arrastando e comparar a imagem com a do app.
