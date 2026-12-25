# Aceitação da versão 0.2

Data: 2026-12-25. Ambiente: Windows 11, Python 3.14 (venv do workspace) e 3.12, Flet 1.1.4, Monaco 0.58, cliente do Studio recompilado para a 0.2.0.

O projeto `examples/notes` foi criado, desenhado, programado e executado pelo próprio Studio. As verificações usaram entrada simulada (mouse e teclado enviados só às janelas do Studio e do app) e capturas de tela. Ninguém operou o Studio diretamente. Os critérios estão em `specs/2026-12-25-acceptance-0.2-design.md`.

## Resultado por critério

| # | Critério | Como foi verificado | Resultado |
|---|---|---|---|
| 1 | Editor (RF-015) | Destaque de sintaxe, aba de prévia e abas fixas, marca de alteração e Ctrl+S (arquivo igual ao texto, com LF). Ctrl+F achou 4 ocorrências e andou entre elas; Ctrl+H substituiu todas, e um Ctrl+Z devolveu o texto original. A busca no projeto abriu a linha certa com o achado selecionado. | Passou |
| 2 | Language server (RF-016) | `self.` listou os componentes do formulário em menos de 0,2 s. Um nome errado foi sublinhado e entrou na aba Problems em 0,5 s. F12 foi para outro arquivo, e Alt+← voltou. | Passou, depois da correção 1 |
| 3 | Execução (RF-017) | F5, Shift+F5 e Ctrl+Shift+F5. Um erro proposital num evento apareceu em vermelho no console, com arquivo e linha, e o app continuou aberto. | Passou |
| 4 | Autocomplete ≤ 500 ms (RNF-004) | `test_completion_latency` | Passou |
| 5 | Diagnósticos ≤ 1 s (RNF-005) | `test_diagnostics_latency` | Passou |
| 6 | Janela do app ≤ 5 s (RNF-006) | `test_startup_time.py`: 1,78 s | Passou |
| 7 | App de ponta a ponta (§21.8) | Projeto criado por "New project"; formulário só com arrastar e Inspector; módulo `notes_store.py` criado no Explorer; eventos criados por duplo clique e pela aba Events. As notas, com acentos, continuaram lá depois de reiniciar. | Passou |
| 8 | Código manual preservado (RF-013, RF-014) | Com a aba aberta e alterações não salvas, o Studio só acrescentou o método no fim e mostrou o corpo selecionado. O `diff` do arquivo final só tem linhas acrescentadas. Reaproveitar um método existente no `on_submit` não mudou o arquivo. Reabrir e salvar deixou os arquivos idênticos. | Passou |
| 9 | App sem o Studio (RF-021) | `uv run python src/main.py` em `examples/notes`, com o Studio fechado. Enter no campo adicionou a nota. | Passou |
| 10 | Qualidade (RNF-015) | Tabela abaixo. | Passou |

## Problemas encontrados e corrigidos

1. **A lista de sugestões engolia o Enter.** Ao digitar uma chamada sem argumentos até o fim, como `clear_notes()`, a lista continuava aberta, porque o pylsp usa `clear_notes()` como rótulo. O Enter aceitava a sugestão em vez de quebrar a linha. Agora o filtro usa só o nome (`test_complete_filters_by_name_only`).
2. **A borda do painel inferior não acompanhava o mouse.** O Flet descarta eventos de arraste que chegam muito juntos, e o Studio somava só os deslocamentos recebidos. Agora a altura sai da posição do ponteiro (`test_dragging_the_border_resizes_within_limits`).
3. **Busca com muitos resultados pesava.** Com 2.000 resultados, o Studio parava por cerca de 1 s e o cliente ganhava 310 MB. O limite caiu para 500: cerca de 0,3 s e 50 MB.

## Medidas

| Medida | Valor |
|---|---|
| Memória do Studio com um projeto e uma aba (*working set* somado) | cerca de 1,1 GB: clientes Flet 400 MB, WebView2 440 a 470 MB, Python e language server 210 a 240 MB |

A soma conta mais de uma vez a memória que os processos compartilham, mas ainda assim passa da meta de 500 MB do RNF-007. A meta é da 1.0, e o item está em `docs/pendencias.md`.

## Observações

- O arraste da borda do painel foi verificado só em parte: na entrada simulada, o Windows reenvia a posição do cursor real e encerra o gesto no meio. Até esse ponto, o painel ficou exatamente onde o ponteiro estava.
- O cliente recompilado tem o ícone, o nome "PyDEI Studio" e a empresa "PyDEI". As preferências passaram para `%APPDATA%\PyDEI\PyDEI Studio`, então o tema escolhido na versão de desenvolvimento volta ao padrão uma vez.

## Suíte completa

| Comando | Resultado |
|---|---|
| `uv run pytest` (3.14), com os 2 testes de latência rodados à parte | 596 passed |
| `pytest` (3.12, venv separado), sem os 2 testes de latência | 594 passed |
| Cobertura de `pydei.core` e `pydei.designer` | 100% de linhas e ramos |
| `uv run ruff check .` e `uv run ruff format --check .` | sem problemas |
| `mkdocs build --strict` | sem avisos |
