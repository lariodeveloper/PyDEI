# Cores no Console

Tarefa 28c do `TAREFAS04.md`. Aprovado em 2026-12-28: o dono achou a saída dos testes sem cor difícil de ler.

## Objetivo

Distinguir erro, aviso e sucesso no Console com um olhar.

## Decisões

1. **Run Tests** roda `pytest --tb=short --color=yes`. O formato `native` mostrava dezenas de linhas internas do pytest em cada falha.
2. O Console desenha as cores ANSI (as 16 do terminal e o negrito), também as que o app do usuário imprimir. Os outros códigos somem do texto.
3. Links: além de `File "x.py", line 8`, também `x.py:8: ` no começo da linha, que é como o pytest e os avisos do Python escrevem.
4. No stderr do app, um aviso do Python ou uma linha de log `WARNING` fica amarelo, e uma linha de log `INFO` ou `DEBUG` fica na cor normal. A linha recuada seguinte acompanha. O resto continua vermelho.
5. "Process exited" fica verde com código 0 e vermelho com outro. Banco atualizado e migração criada também aparecem no Console, em verde.
6. As cores são do tema, com contraste mínimo de 4,5:1 no claro e no escuro.
7. **Copy all** e **Go to Last Error** usam o texto sem os códigos. Um aviso não conta como último erro.

## Alternativas

- **Colorir pelo texto do pytest** (`FAILED`, `passed`): repetiria mal o que o próprio pytest já marca.
- **Um terminal embutido:** está nas pendências.

## Fora

Cor de fundo, itálico, 256 cores e cor que passa de uma linha para outra (pendências).
