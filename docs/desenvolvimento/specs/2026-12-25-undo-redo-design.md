# Undo/redo no designer

Tarefa 4 do `TAREFAS04.md`. Requisito: RF-008. Data: 2026-12-25. Situação: aprovada em 2026-12-25.

## Desenho

- `StudioState.apply` guarda o texto do formulário (`dumps`) e a seleção antes de cada mudança. `undo()` e `redo()` trocam o documento pelo guardado. Uma operação que não muda nada não cria passo.
- `dirty` passa a ser "o texto é diferente do salvo".
- Mudanças seguidas de um número, na mesma propriedade e com menos de 1 s entre elas, são um passo só (botões − e +).
- Até 100 passos. O histórico continua depois de salvar e é apagado ao abrir outro formulário ou fechar o atual.
- **Eventos:** o undo desfaz a ligação. O método fica no `.py`, e o designer avisa.
- **Teclas:** Ctrl+Z, Ctrl+Y e Ctrl+Shift+Z na janela do designer, e dois botões no topo da área de design.
- **Campos do Inspector:** com texto ainda não aplicado, na busca ou num diálogo, a tecla é do texto. Com o valor já aplicado, é do formulário.

## O campo de texto do Flutter

O campo com foco sempre desfaz o próprio texto, e a tecla chega também à página. Depois de um undo do formulário, o campo antigo ficaria com um texto velho, que o blur aplicaria de volta. Por isso cada undo aumenta `state.revision`: o Inspector refaz os editores, e um campo de uma revisão anterior não aplica mais nada.

## Abordagens

- **A (escolhida): uma cópia do formulário por passo.** Serve a qualquer operação, inclusive as próximas (colar, agrupar, abas). Custa memória, limitada pelos 100 passos.
- **B: o inverso de cada operação.** Gasta menos memória, mas cada operação nova exige o seu inverso e um teste a mais.

## Fora desta tarefa

Undo do arquivo `.py` pelo designer: o editor já tem o seu.

## Testes

Uma sequência com todas as operações, desfeita por inteiro e salva, devolve o arquivo original byte a byte. Teclas e campos conferidos no Studio real.
