# Correções do tutorial: árvore, eventos e diálogos

Tarefa 28d do `TAREFAS04.md`. Aprovado em 2026-12-28, depois que o dono montou a janela principal e o login do app de contas.

## Objetivo

Mostrar que uma ação funcionou e avisar do que está errado antes de o app rodar.

## Decisões

1. **Evento criado:** Enter, dois cliques ou Create mostram "Created on_x_click in login.py" no Designer e abrem a aba Events. Se o método já existe, a mensagem diz em que arquivo está.
2. **Marcas na árvore:** um raio para quem tem evento; um aviso vermelho quando o código não tem o método. Ficam presas à direita, para um nome comprido não as esconder.
3. **Arrastar na árvore:** antes, depois ou dentro de um container, com vários selecionados e com Ctrl+Z. Aceita também os cartões de Components.
4. **`border_radius` no Dialog**, com padrão 28 (o do Material).
5. **Renomear religa o evento** quando o método antigo não existe no código e o do nome novo existe.
6. **Erro de opção** com até dez das opções aceitas.
7. **Vírgulas:** uma única linha com vírgulas vira várias opções. As séries de um Chart não mudam.
8. **`focus()`** em TextField, TextArea, NumberField, DatePicker, Select, Button e Table.

## Alternativas

- **Separar sempre pelas vírgulas:** quebraria opções como "Silva, Ana".
- **Só a mensagem, sem marcas na árvore:** ela some em segundos, e um método que falta só apareceria ao rodar.

## Fora

Rolar a árvore durante o arrasto e `focus()` no CheckBox e no RadioGroup (pendências).
