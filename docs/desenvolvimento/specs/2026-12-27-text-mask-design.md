# Máscara no TextField

Tarefa 22 do `TAREFAS04.md`. Aprovada em 2026-12-27.

## A propriedade `mask`

- `0` é um dígito, `L` uma letra e `A` letra ou dígito. O resto é pontuação; outra letra ou outro dígito é recusado, porque se confundiria com o que a pessoa digita.
- `|` separa máscaras. O campo usa a que o texto completa ou, se nenhuma, a primeira em que ele cabe: no 12º caractere, o CPF vira CNPJ. O `A` atende o CNPJ alfanumérico.
- As letras viram maiúsculas.
- O Inspector oferece máscaras prontas (`MASKS`, em `strings.py`).

## Decisões

1. **`value` vem sem a pontuação**, para a busca e a comparação no banco não dependerem de como a pessoa digitou. `text` é o que o campo mostra. O código atribui `value` com ou sem pontuação.
2. **`valid` é `False` com o texto incompleto**, mas `value` continua com o que há, ao contrário do DatePicker: um texto incompleto ainda é um texto.
3. **Atribuir o que não cabe não dá erro:** o campo mostra em vermelho. Senão, um cadastro antigo errado não abriria para ser corrigido.
4. **A pontuação aparece enquanto se digita no fim do texto.** Uma mudança no meio, ou uma tecla apagada, espera o Enter ou a saída do campo. Medido no Flet: escrever o texto de novo leva o cursor para o fim, e a tecla seguinte cairia no lugar errado.
5. **Sem `mask`, o TextField não muda.**

## Fora

- O dígito verificador do CPF e do CNPJ: a máscara confere o formato, não se o número existe.

## Alternativas descartadas

- **Pontuação só ao sair do campo:** mais simples, mas a pessoa digitaria 14 dígitos sem ver onde está.
- **`value` com a pontuação:** o banco teria o mesmo CPF escrito de dois jeitos.
- **Um componente próprio:** seria um TextField com uma propriedade a mais.
