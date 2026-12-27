# Plano: desempenho das aplicações geradas

**Goal:** uma aplicação gerada não custa mais que a mesma em Flet (RNF-019).

**Spec:** `docs/desenvolvimento/specs/2026-12-26-runtime-performance-design.md`

**Review Focus:** atualização perdida entre threads; mudança pelo `.control` que não aparece; ordem entre uma atribuição e uma chamada ao controle; formulário antigo que deixa de abrir; propriedade que muda a caixa e só atualiza o controle.

1. Testes com uma sessão real do Flet que anotam o que é comparado.
2. Desligar a atualização automática; `.control` e `page` marcados e atualizados no fim do método.
3. Agrupar as atualizações; `apply_prop` devolve o que mudou.
4. Linhas da `Table` isoladas e mais leves.
5. Core em `dataclasses`, com limite de níveis; JSON Schema escrito à mão.
6. Medir de novo em janela real e atualizar os documentos.
