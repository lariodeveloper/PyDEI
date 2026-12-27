# Componentes de apoio (tarefa 28 da 0.4, RF-011)

Aprovado em 2026-12-27, em dois PRs: primeiro RadioGroup, ProgressBar e StatusBar; depois o Chart, que exige recompilar o cliente do Studio.

## RadioGroup

Uma opção entre poucas, todas à vista. As opções são uma lista, como no Select, e não um componente para cada uma: a árvore fica menor, e o código usa `value`, `text` e um dicionário de opções do mesmo jeito.

`options`, `value`, `label`, `horizontal`, os textos, a caixa comum, `disabled`, `autofocus`; `on_change`.

## ProgressBar

`value`, `max` (100), `indeterminate`, `color`, `bgcolor` (o trilho) e a caixa comum. `value` e `max` aceitam frações. Fora dos limites, a barra fica vazia ou cheia, sem erro: um laço que passa de um não pode derrubar o trabalho. Sem largura, tem 200, porque numa Row o Flutter não aceita uma barra sem limite.

## StatusBar

Um container, como a ToolBar, só no Form e só uma. O designer a mantém como último filho, e ela encosta nas bordas de baixo da janela. Uma nova já vem com um Label. Aceita Separator.

Colar um segundo MenuBar ou StatusBar é recusado, como já era ao adicionar.

## Chart

- `kind` (`bar`, `line`, `pie`), `series` (nomes), `legend` e a caixa comum. Os dados chegam pelo código em `rows`, como na Table: `[["Jan", 1200, 800], ...]`, um rótulo e um número para cada série. Na pizza vale a primeira série, e cada linha é uma fatia.
- Desenhado com `flet-charts`, na versão exata do Flet. A biblioteca entra só pelo Project Settings.
- O Chart está sempre na paleta, e a área de design o desenha com dados de exemplo. Sem a biblioteca no projeto, o Studio avisa ao colocar um, e o erro ao rodar diz o que fazer.
- O cliente do Studio passa a incluir o `flet-charts`.

**Alternativas:** o Chart só na paleta de quem tem a biblioteca (ninguém descobriria que existe) e um desenho próprio no lugar do gráfico na área de design (dispensa recompilar, mas mostra outra coisa).

## Fora do escopo

Cor de cada série, barras empilhadas, clique numa barra ou fatia e salvar o gráfico como imagem.
