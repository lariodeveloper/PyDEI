# Designer pelo teclado

Tarefa 6 do `TAREFAS04.md`. Requisitos: RNF-011, §7.5, §19.7. Data: 2026-12-26. Situação: aprovada em 2026-12-26.

## Quem recebe as teclas

A área de design continua sem foco, porque cada mudança a redesenha. A árvore recebe as teclas, e a seleção aparece nos dois lugares. Clicar num componente, em qualquer um dos dois, põe o foco na árvore.

O Flutter usa as setas para mover o foco entre os controles, e o `KeyboardListener` do Flet não as segura: a primeira seta já tira o foco dele. Um campo de texto segura. Por isso a árvore tem um `TextField` somente leitura e invisível, que só serve para ter o foco. As teclas chegam por `page.on_keyboard_event`.

## Teclas da árvore

| Tecla | O que faz |
|---|---|
| ↑ ↓, Home, End | linha anterior, próxima, primeira, última |
| → | expande o container, ou vai para o primeiro filho |
| ← | recolhe o container, ou vai para o container de fora |
| Shift+↑ ↓ | aumenta ou diminui a seleção |
| Enter | evento padrão, como o duplo clique |
| F2 | campo `name` do Inspector; Enter nele volta para a árvore |
| Menu, Shift+F10 | menu do botão direito |
| Alt+↑ ↓ | troca de posição dentro do container |
| Alt+← | sai do container, para logo depois dele |
| Alt+→ | entra no fim do container vizinho: o de cima, senão o de baixo |

As setas seguem a ordem da árvore também numa Row. Mover vale para a seleção inteira, se ela está num container só.

F6 e Shift+F6 passam entre a busca da paleta, a árvore e a busca do Inspector, em qualquer lugar da janela.

## Árvore

Os containers com filhos têm uma seta para expandir e recolher. Selecionar um componente recolhido abre os containers dele. Recolher um container com um filho selecionado seleciona o container. O que está recolhido fica no `StudioState`, porque as teclas dependem das linhas visíveis. Não é gravado.

## Ordem do Tab

O Tab do Flutter segue a posição na tela e passaria da paleta para o Inspector no meio dos cartões. O Flet não tem grupo de foco, mas o `RadioGroup` é um, e sem nenhum `Radio` dentro ele não faz mais nada. Ele envolve a paleta, a árvore e o Inspector.

## Paleta

- Os cartões recebem foco, e Enter adiciona. Na busca, Enter adiciona o primeiro resultado. Com o mouse, é o duplo clique.
- O componente entra no fim do container selecionado, ou depois do componente selecionado, e fica selecionado. O foco continua na paleta.
- O Flet avisa do Enter num cartão como um clique comum. A janela informa a tecla à paleta, que separa os dois casos pelo tempo.

## Leitor de tela

Cartões e campos do Inspector têm rótulo, junto com o próprio controle (`MergeSemantics`). As linhas da árvore usam o texto e dizem se estão selecionadas e abertas. Os botões usam a dica. Mudar a seleção pelo teclado anuncia o componente (`SemanticsService`), porque o foco não muda de lugar.

## Abordagens

- **A (escolhida): só a árvore recebe as teclas.** Um lugar com foco, que nunca é refeito.
- **B: cada componente da área de design recebe foco.** As setas seguiriam a posição na tela, mas o foco se perderia a cada mudança e o Tab do Inspector cairia ali.

## Fora desta tarefa

Zoom e alto contraste da interface: 1.0.

## Testes

Movimentos no `pydei.designer`, navegação no `StudioState`. No Studio real, o formulário do tutorial "Your first app" montado só com o teclado.
