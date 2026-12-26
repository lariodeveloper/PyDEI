# Copy/paste e seleção múltipla no designer

Tarefa 5 do `TAREFAS04.md`. Requisito: RF-009, §7.2. Data: 2026-12-25. Situação: aprovada em 2026-12-25.

## Copiar e colar

- Ctrl+C, Ctrl+X, Ctrl+V e Ctrl+D (duplicar), com os filhos junto. Num campo de texto, as teclas são do texto.
- A cópia fica na memória do Studio e serve a todos os formulários do projeto. Não passa pela área de transferência do Windows.
- **Onde cola:** dentro do container selecionado, no fim; depois do componente selecionado, se ele não é um container; no fim do formulário, sem seleção. Se o selecionado é o que foi copiado ou o que acabou de ser colado, a cópia fica ao lado dele: colar duas vezes não põe uma Row dentro da outra.
- **Duplicar** põe as cópias depois do último selecionado e não mexe no que foi copiado antes.
- **Nomes:** o nome fica se estiver livre no destino. Se não, recebe o próximo número (`button2` vira `button3`). Cada componente recebe um `id` novo.
- **Eventos:** no mesmo formulário, continuam ligados ao mesmo método. Em outro, ficam vazios, porque o método não existe no `.py` dele.

## Seleção múltipla

- `StudioState.selected` é uma lista. `selected_id` continua existindo e é o último selecionado.
- Ctrl+clique acrescenta ou tira. Shift+clique seleciona o intervalo na árvore e, na área de design, faz o mesmo que o Ctrl+clique.
- O formulário é sempre selecionado sozinho.
- Apagar, mover, copiar, recortar e duplicar agem na seleção inteira, na ordem da árvore. O filho de um container também selecionado vai junto com ele.
- O passo do undo guarda a seleção inteira.

## Inspector

Com vários selecionados, mostra quantos são e as propriedades em comum: mesmo nome, tipo e opções. O valor padrão pode ser diferente entre eles.

- Valores diferentes: campo vazio com a dica "mixed". Num interruptor, a palavra aparece ao lado.
- Um valor novo vale para todos. O − e o +, os quatro lados e o botão de voltar ao padrão partem do valor de cada um.
- Um valor inválido para um deles não muda nenhum.
- Nome e eventos não aparecem.

## Menu do botão direito

Cut, Copy, Paste, Duplicate, Delete e um "Wrap in" para cada container. Clicar fora da seleção seleciona antes o componente clicado.

"Wrap in" exige que os selecionados estejam no mesmo container. O novo container entra no lugar do primeiro.

Há um só `ContextMenu` por painel, aberto pelo `on_secondary_tap_up` do componente: um por componente ficaria aninhado, e os de fora também abririam.

## Ctrl e Shift durante o clique

Os eventos de clique do Flet não trazem as teclas pressionadas, e o `KeyboardListener` só as vê com o foco, que a área de design não recebe. `studio/keys.py` pergunta ao Windows (`GetAsyncKeyState`). Linux e macOS precisarão do seu.

## Abordagens do Inspector

- **A (escolhida): editar as propriedades em comum**, como no Delphi.
- **B: só mostrar quantos são.** Menos código, mas cada propriedade seria mudada componente por componente.

## Testes

Operações no `pydei.designer`, com 100% de cobertura. No Studio, uma Row com botões colada em outro formulário, com nomes válidos, e cada operação desfeita com um Ctrl+Z. Cliques, teclas e menu conferidos no Studio real.
