# Table: ordenar, formatar, colorir, marcar várias e paginar

Tarefa 24 do `TAREFAS04.md`. Aprovada em 2026-12-27. Completa `2026-12-26-table-dialog-design.md`.

**Regra principal:** o número de uma linha é sempre o que ela tem em `rows`, em qualquer ordem ou página. Vale para `selected_index`, `checked_rows` e `event.data`. Assim, `self.contas[event.data]` nunca pega a conta errada.

## Ordenar

- Clicar no cabeçalho ordena em ordem crescente e, de novo, em decrescente. Uma seta mostra a coluna.
- A ordem é a dos valores: números, depois datas, depois textos sem acentos nem maiúsculas. Os vazios são os últimos nos dois sentidos.
- Vale para a lista inteira, volta para a primeira página e continua quando `rows` muda. Trocar `columns` a desfaz.

## Formato

- Cada coluna tem `format` (`text`, `number` ou `date`) e `decimals` (0 a 20; vazio é 2), no formato do Windows.
- Números e datas em texto também servem, como os do SQLite. O que não serve aparece como veio.
- No editor de colunas, escolher `number` alinha à direita.

## Cor da linha

- `row_color`, só no código, é uma função que recebe a linha e devolve uma cor ou `None`. A cor é a do texto: o fundo já mostra a seleção.
- É chamada quando `rows` ou `row_color` muda, e nunca ao rolar ou ordenar. Um erro nela aparece no método que fez a atribuição.

## Marcar várias

- `multi_select` mostra uma caixa em cada linha e uma no cabeçalho, que vale só para a página visível. A barra de espaço marca a linha atual.
- `checked_rows` e o evento `on_check`, com os números em `event.data`. Marcar não muda a seleção. Trocar `rows` desmarca tudo.

## Páginas

- `page_size`: 0 mostra tudo. Só as linhas da página viram controles. As setas passam de uma página para outra, e atribuir `selected_index` abre a página da linha.

## Rolagem horizontal

- Aparece quando as larguras não cabem. Uma coluna sem largura conta como 80. O cabeçalho rola junto.

## Medidas

| | |
|---|---|
| 5 000 linhas, páginas de 50 | 0,04 s |
| 1 000 linhas sem páginas | 0,4 s, como antes; 0,5 s com as caixas |
| Ordenar 1 000 sem páginas | 0,1 s |

## Alternativas descartadas

- **Ctrl+clique:** não aparece na tela, e um clique comum apaga as marcas.
- **Mudar a ordem de `rows`:** o código com a sua própria lista pegaria a linha errada.
- **Buscar cada página no banco:** a ordem também teria de vir do banco. Fica em `docs/pendencias.md`.
