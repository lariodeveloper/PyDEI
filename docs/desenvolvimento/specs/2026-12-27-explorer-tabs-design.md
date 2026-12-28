# Explorer, abas e fim do depurador

Tarefa 28a do `TAREFAS04.md`. Aprovado em 2026-12-27, a partir do que o dono sentiu falta ao criar o app de contas no Studio.

## Objetivo

- Renomear com F2 no Explorer.
- Saber qual `users.py` está em cada aba.
- Começar a escrever logo depois de criar um arquivo.
- O depurador não deixar processos abertos depois que o app fecha.

## Decisões

1. **Foco no Explorer.** Um clique abre o arquivo e deixa o teclado no Explorer, que ganha a mesma borda da Component Tree. O segundo clique rápido fixa a aba e leva o teclado para o texto, como no VS Code. Sem isso, o F2 iria para o editor.
2. **F2** renomeia a linha selecionada, se ela aparece, com a janela do menu. O nome vem selecionado sem a extensão, e Esc cancela. Isso vale para todas as perguntas de uma linha do Studio.
3. **Abas repetidas** mostram, em cinza, o menor fim da pasta que as distingue: `services` ou `db/models`. A dica de toda aba é o caminho dentro do projeto.
4. **Arquivo novo** abre em aba fixa, com o teclado no texto. Uma pasta nova não abre nada.
5. **Fim do depurador.** O adaptador do debugpy avisa `terminated` e só termina quando o cliente pede `disconnect`. O Studio nunca pedia, e cada F5 deixava dois processos até o Studio fechar. O pedido vale também para a execução anterior, num Restart.
6. `.pytest_cache` e `.ruff_cache` não aparecem no Explorer nem na busca.

## Alternativas

- **Renomear na própria linha:** mais bonito, mas a janela já existe, valida e serve também aos formulários.
- **Pasta em todas as abas:** ocupa espaço quando não há dúvida.

## Fora

Setas, Enter e Delete no Explorer (pendência), painel Database e terminal (pendências). O menu Database é a tarefa 28b.
