# Canvas: aparência e navegação (tarefa 10 da 0.4)

Requisitos: RF-004, §7.2. Data: 2026-12-26. Situação: aprovada em 2026-12-26.

## Objetivo

A área de design mostra o formulário como ele vai ficar, deixa claro onde cada componente começa e termina, e o arrasto continua certo em qualquer zoom.

## Decisões

- **O tema do canvas é só uma visualização.** System, Light ou Dark, guardado nas preferências do Studio, nunca no projeto.
- **Sem mockups.** A referência é a imagem da proposta (`propostas/2026-12-24-redesign/`).
- **Zoom e pan pelo `InteractiveViewer`, com o zoom dele desligado.** A roda dele daria zoom e rolaria os containers ao mesmo tempo. O Studio trata a roda e chama `zoom` e `pan`.

## Moldura

- O `Form` aparece com barra de título e o conteúdo no tamanho que terá no app. `width` e `height` são o tamanho da janela por fora; a borda e o título do Windows tomam 14 × 38 (medido a 125%: 14,4 × 37,6).
- O `Dialog` é só a caixa. Acima dos dois ficam o nome e o tamanho.
- O fundo pontilhado é uma imagem repetida, que acompanha o zoom.

## Componentes

- Todo container tem o contorno fino. O componente selecionado tem contorno azul e o nome acima dele; por dentro quando o container rola e cortaria o nome.
- Alças à direita, embaixo e no canto, só com um componente selecionado. Nome e alças têm tamanho fixo na tela.
- Uma alça só aparece se a propriedade existe e o layout a obedece naquele eixo: não com `expand` que vale, `stretch`, coluna de Grid, nem com os dois lados presos num Stack. Também some quando o componente é pequeno demais na tela.
- Durante o arrasto aparecem o contorno novo e a medida. Ao soltar, é um passo de undo. Mínimos e máximos são respeitados. Soltar fora da área de design cancela.
- A alça é um `Draggable`, e um `DragTarget` em volta do canvas acompanha o mouse. O componente também é um `Draggable`, que começa depois de 1 px; um `on_pan_update` só começa depois de 2, e num movimento lento o componente era movido no lugar.

## Navegação

| Ação | Como |
|---|---|
| Zoom, 25% a 400% | botões, lista de valores, `Ctrl`+roda no ponto do mouse, `Ctrl` `+` / `-` |
| 100% | `Ctrl+0` |
| Caber na tela | botão; nunca passa de 100% |
| Mover | arrastar o fundo ou uma parte vazia do formulário; roda; `Shift`+roda para os lados |

Um formulário aberto fica centralizado e, se não couber, ajustado. Mudar o formulário não mexe no zoom nem na posição.

## Arrasto com zoom

O Flutter informa o canto do que é arrastado. O mouse está nesse ponto mais o ponto agarrado **dividido pelo zoom**. Num Stack, o canto do componente é o do mouse menos o ponto agarrado.

## Limites, em `docs/pendencias.md`

Tema como configuração do app; `Ctrl`+roda sobre container com rolagem também o rola; roda sobre container com rolagem não move o canvas; área do formulário em outras escalas do Windows; caminho do componente no rodapé.

## Testes

Unidade: conta do arrasto com zoom, eixos das alças, valor da alça, undo, contas do zoom, preferência. No Studio real: a condição da tarefa, a 50%, 100% e 200%, e o conteúdo comparado com o do app.
