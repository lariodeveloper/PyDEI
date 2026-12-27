# Select com valor e busca

Tarefa 23 do `TAREFAS04.md`. Aprovada em 2026-12-27.

## Valor separado do texto

- No código, `options` aceita também um dicionário `{valor: texto}`. `value` devolve a chave, com o tipo original, e `text` o que o campo mostra. Os textos podem se repetir.
- Uma lista de textos continua como antes, e o `.pydeiform` não muda: ids vêm do banco, não do designer.
- `None` não pode ser chave, porque é "nada escolhido".

## Propriedade `search`

- O campo abre uma janela de busca, com o clique, a seta para baixo, a barra de espaço ou o Enter.
- A busca ignora acentos e maiúsculas, em qualquer parte do texto. Os que começam com o que foi escrito vêm primeiro.
- As setas e o Enter escolhem; o Esc fecha só a janela. **Clear** volta para nada escolhido.
- Aparecem até 100 opções, com um aviso. Os textos saem em português ou inglês, conforme o Windows.
- Só o designer define `search`: são dois controles diferentes do Flet.

## O que foi medido no Flet 1.1.4

- `ft.Dropdown` com `editable` e `enable_filter` aguenta 1 000 opções, mas "acao" não acha "Ação", e um texto qualquer fica no campo com o valor antigo por trás.
- Trocar as opções a cada tecla fecha o menu e perde letras.

## Alternativa descartada

- **Uma lista própria embaixo do campo:** exige calcular a posição na tela, na rolagem e dentro de diálogos.
