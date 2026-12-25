# Aceitação e release 0.2.0 (tarefa 15)

Data: 2026-12-25. Situação: aprovado.

## Objetivo

Verificar a versão 0.2 inteira, no Studio real, e publicá-la no `main`.

## Critérios de aceitação

| # | Critério | Origem | Como verificar |
|---|---|---|---|
| 1 | Editor com destaque de sintaxe, abas, localizar e substituir | RF-015 | Studio real |
| 2 | Autocomplete, erros sublinhados e ir para definição | RF-016 | Studio real |
| 3 | Executar, parar e reiniciar, com saída e erros no console | RF-017 | Studio real |
| 4 | Autocomplete em até 500 ms em 95% dos pedidos | RNF-004 | `test_completion_latency` |
| 5 | Diagnósticos em até 1 s | RNF-005 | `test_diagnostics_latency` |
| 6 | Janela do app em até 5 s depois do Run | RNF-006 | `test_startup_time.py` |
| 7 | App pequeno criado do início ao fim só com o PyDEI | §21.8 | Studio real |
| 8 | O designer não altera código escrito à mão, com a aba aberta | RF-013, RF-014 | Comparação do arquivo |
| 9 | O app roda sem o Studio | RF-021 | `uv run python src/main.py` |
| 10 | Testes em 3.12 e 3.14, 100% de cobertura em core e designer, ruff e site | RNF-015 | Comandos |

## App de teste

`examples/notes`: digitar uma nota, clicar em Add, vê-la na lista e encontrá-la gravada ao reabrir. Usa os cinco componentes e um módulo em `src/services`, para passar também por um arquivo que não é de formulário.

## Pendências resolvidas nesta tarefa

As marcadas com "0.2, tarefa 15" em `docs/pendencias.md`: memória dos dois clientes (meta de 500 MB do RNF-007, informativa), busca com muitos resultados, ícone e nome da empresa do cliente, e evento inserido pelo designer com a aba aberta.

## Abordagens para a release

- **A (escolhida):** tag do git flow e uma GitHub Release com as novidades em inglês. Quem chega pelo README encontra o que mudou.
- **B:** só a tag. Menos trabalho, mas as novidades ficam escondidas nos commits.

## Passos

1. Uma PR para o `develop` com o relatório, o app de teste, a versão 0.2.0 nos cinco pacotes, no cliente, no About e no README, e as correções dos defeitos encontrados.
2. Depois do merge, com a integração contínua verde e o ok do dono: `git flow release start 0.2.0` e `finish`, push de `main`, `develop` e da tag, e a GitHub Release.
3. Conferir o site publicado e os links do README.
