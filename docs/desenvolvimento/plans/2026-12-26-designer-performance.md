# Plano: desempenho do designer e testes de interface

**Goal:** o designer envia só o que mudou, e as metas RNF-002 e RNF-003 têm testes.

**Spec:** `docs/desenvolvimento/specs/2026-12-26-designer-performance-design.md`

**Review Focus:** tela diferente do formulário depois de desfazer; componente que muda de contêiner e para de responder; clique num componente já apagado; alças do componente errado; zoom com componentes guardados.

1. Testes: o que é comparado e enviado; sequências aleatórias iguais ao desenho do zero.
2. `_Slot` e chaves na área de design; `CanvasView.change`; `apply_props` no runtime.
3. Linhas da árvore guardadas; título e botões só quando mudam.
4. Conferir no Studio real, pixel a pixel, e medir.
5. Roteiro com janelas reais e job `interface` no CI.
