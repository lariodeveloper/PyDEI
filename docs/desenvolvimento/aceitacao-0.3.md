# Aceitação da versão 0.3

Data: 2026-12-25. Ambiente: Windows 11, Python 3.14 (venv do workspace), 3.13 (projeto de teste) e 3.12, Flet 1.1.4, Monaco 0.58, debugpy 1.8.23, cliente do Studio recompilado para a 0.3.0.

O projeto `examples/split-bill` foi criado, desenhado, programado, executado e depurado pelo próprio Studio. As verificações usaram entrada simulada (mouse e teclado enviados só às janelas do Studio e do app) e capturas de tela. O código entrou no editor colado, não digitado tecla a tecla. Ninguém operou o Studio diretamente. Os critérios estão em `specs/2026-12-25-acceptance-0.3-design.md`.

## Resultado por critério

| # | Critério | Como foi verificado | Resultado |
|---|---|---|---|
| 1 | Breakpoints (RF-018) | F9 criou e removeu. Uma linha inserida acima moveu a marca de 18 para 19, e o Ctrl+Z a devolveu. Depois de fechar e abrir o Studio, a marca estava lá. O clique na margem foi verificado na tarefa 11. | Passou |
| 2 | Continuar, passo a passo e Pause (RF-018) | Over andou linha a linha, Into entrou em `bill.share` (outro arquivo, aberto pelo Studio), Out voltou ao evento, e Continue soltou o app. Pause com o app ocioso parou no evento seguinte, no `run(...)`, como o guia explica. | Passou |
| 3 | `def` e `async def` (§10.3) | Breakpoint e Over em `on_split_button_click` (`def`) e em `on_save_button_click` (`async def`, passando por um `await`). | Passou |
| 4 | Variáveis, call stack e hover (RF-018) | Os valores mudaram a cada passo (`total`, `people`), a pilha mostrou quem chamou `share`, e apontar para `people` mostrou `int = 0`. | Passou |
| 5 | Parada em erros (RF-018, §10.3) | `ZeroDivisionError` no evento `def` e `AttributeError` no `async def`: parada na linha certa, com a mensagem embaixo. Depois de Continue, o app seguiu aberto, mostrou o erro na janela, e o traceback foi para o Console. | Passou |
| 6 | Execução (RF-017) | Run, Stop e Restart. O link do traceback e o F4 abriram a linha do erro. No Stop, o código depois do `run(...)` rodou, e o app fechou em 0,7 s. | Passou |
| 7 | Configuração de execução (§13.1) | `--tip 10` e `CURRENCY=R$`, criados no diálogo, deram `R$27.50 each` para 100 dividido por 4, em Run e em Debug. | Passou |
| 8 | Janela do app ≤ 5 s (RNF-006) | Do clique à janela: 2,4 a 3,5 s em Run e 3,4 s em Debug. `test_startup_time.py`: 2,00 s. | Passou |
| 9 | Autocomplete e diagnósticos (RNF-004, RNF-005) | `test_completion_latency` e `test_diagnostics_latency` | Passou |
| 10 | Código manual preservado (RF-013, RF-014) | Com a aba aberta e uma alteração não salva, criar o evento async só acrescentou o método no fim. O resto do texto ficou idêntico. | Passou |
| 11 | App de ponta a ponta (§21.8) | Projeto criado pelo Studio, form só com arrastar e Inspector, módulo criado no Explorer, eventos por duplo clique e pela aba Events. Os dois erros da primeira versão foram encontrados pelo debugger e corrigidos no editor. | Passou |
| 12 | App sem o Studio (RF-021) | `uv run python src/main.py --tip 20`, com o Studio fechado, calculou e gravou `$30.00 each`. Não há debugpy no `.venv` nem nos arquivos do projeto. | Passou |
| 13 | Qualidade (RNF-015) | Tabela abaixo. | Passou |

## Problema encontrado e corrigido

- **Mensagem deslocada no diálogo de configurações.** Sem nenhuma configuração, o texto de ajuda aparecia só na metade direita, porque o formulário escondido continuava ocupando espaço. Os dois agora ficam no mesmo lugar. Verificado na tela.

## Suíte completa

| Comando | Resultado |
|---|---|
| `uv run pytest` (3.14) | 758 passed |
| `pytest` (3.12, venv separado) | 758 passed |
| Cobertura de `pydei.core` e `pydei.designer` | 100% de linhas e ramos |
| `uv run ruff check .` e `uv run ruff format --check .` | sem problemas |
| `mkdocs build --strict` | sem avisos |

As suítes foram divididas em três partes, rodadas em paralelo.
