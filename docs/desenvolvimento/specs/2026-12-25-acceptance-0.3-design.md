# Aceitação e release 0.3.0 (tarefa 12)

Data: 2026-12-25. Situação: aprovado.

## Objetivo

Verificar a versão 0.3 inteira, no Studio real, e publicá-la no `main`.

## Critérios de aceitação

| # | Critério | Origem | Como verificar |
|---|---|---|---|
| 1 | Breakpoints: criar, remover, seguir as edições e voltar ao reabrir o projeto | RF-018 | Studio real |
| 2 | Continuar, Over, Into, Out e Pause | RF-018 | Studio real |
| 3 | Breakpoint e passo a passo em eventos `def` e `async def` | §10.3 | Studio real |
| 4 | Variáveis, call stack e valor ao apontar no código | RF-018 | Studio real |
| 5 | Parada em erros, em `def` e `async def`: o app continua vivo depois de Continue, com o traceback no Console | RF-018, §10.3 | Studio real |
| 6 | Run, Stop e Restart, com links no traceback, F4 e fechamento gracioso | RF-017 | Studio real |
| 7 | Configuração de execução com argumentos e variáveis, em Run e em Debug | §13.1 | Studio real |
| 8 | Janela do app em até 5 s, com Run e com Debug | RNF-006 | `test_startup_time.py` e Studio real |
| 9 | Autocomplete em até 500 ms e diagnósticos em até 1 s | RNF-004, RNF-005 | Testes de latência |
| 10 | O designer não altera o código escrito à mão, com a aba aberta | RF-013, RF-014 | Comparação do arquivo |
| 11 | App criado e depurado do início ao fim só com o PyDEI | §21.8 | Studio real |
| 12 | O app roda sem o Studio, e nada do debugger fica no projeto | RF-021 | `uv run python src/main.py` |
| 13 | Testes no 3.12 e no 3.14, cobertura de 100% em core e designer, ruff e site | RNF-015 | Comandos |

## App de teste

`examples/split-bill` divide uma conta: total, número de pessoas, um botão que calcula (`def`) e outro que grava o resultado (`async def`). O cálculo fica em `src/services`. A gorjeta (`--tip`) e a moeda (`CURRENCY`) vêm de uma configuração de execução. A primeira versão tem dois erros comuns, encontrados com o debugger: dividir por zero pessoas e gravar antes de calcular. A alternativa era repetir com o `examples/notes`, mas o app já existe, e o critério 11 ficaria incompleto.

## Passos

1. Uma PR para o `develop` com o relatório `aceitacao-0.3.md`, o app de teste, a versão 0.3.0 e as correções dos defeitos pequenos encontrados. Um defeito grande volta ao dono antes.
2. Depois do merge e do ok do dono: `git flow release start 0.3.0` e `finish`, push de `main`, `develop` e da tag, e a GitHub Release com as novidades em inglês.
3. Conferir o site publicado e os links do README.
