# Plano: correções do tutorial

Spec: `docs/desenvolvimento/specs/2026-12-28-tutorial-fixes-design.md`. Cada passo começa pelo teste.

1. **core:** `not_an_option(value, options)` e `border_radius` no Dialog.
2. **designer:** `parse_options(text, commas=True)`.
3. **runtime:** `focus()` nos componentes que recebem o foco; cantos do Dialog.
4. **event_flow.py e window.py:** `open_event_method(..., written)` diz se o método é novo; mensagem no Designer.
5. **code_sync.py:** religar o evento ao renomear.
6. **tree.py:** marcas dos eventos e arrastar.
7. Guia, pendências, conferência no Studio e no app reais, e suítes.
