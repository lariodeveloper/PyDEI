# NumberField

Tarefa 21 do `TAREFAS04.md`. Aprovada em 2026-12-27.

## O componente

Um campo de texto alinhado à direita que só aceita números.

- **No código**, `value`, `min_value` e `max_value` são `Decimal` ou `None`. Dá para atribuir `int`, `float` ou `Decimal`. `valid`, que só existe no código, diz se o texto serve.
- **No `.pydeiform`**, são textos com ponto (`"1234.50"`), que não perdem precisão. É o tipo de propriedade novo `Number`.
- **Propriedades:** `decimals` (2), `thousands`, `prefix`, `suffix`, os dois limites e as do DatePicker, mais `text_align`, que começa em `end`.
- **Eventos:** `on_change`, `on_focus` e `on_blur`.

## Decisões

1. **`Decimal`, e não `float`**, que erra centavos.
2. **Separadores do Windows** (`sDecimal` e `sThousand`). A moeda vem de `prefix`: ela é do dado, não do computador.
3. **Um texto duvidoso é erro.** Com vírgula decimal, `12.50` pode ser 12,50 ou 1250; aceitar qualquer um poderia multiplicar o valor por cem. O separador de milhar só vale no lugar certo.
4. **Casas demais** no que a pessoa digita também é erro. O que o **código** atribui é arredondado, com o meio para cima, porque uma divisão sempre tem casas demais.
5. **O resto é como no DatePicker:** `value` lido do texto na hora, `on_change` no Enter ou ao sair do campo, erro embaixo com um exemplo do formato ou o limite, `ValueError` ao atribuir fora dos limites e Enter no botão padrão só com um valor válido.
6. **Uma base comum**, `TypedField` na tela e `_Typed` nos componentes, tem o que os dois campos dividem.

## Alternativa descartada

- **Digitar como num caixa eletrônico**, com os centavos entrando pela direita: rápido para dinheiro, mas estranho para quantidade e porcentagem, e ruim para corrigir no meio.
