# Select com valor e busca: plano

Spec: `docs/desenvolvimento/specs/2026-12-27-select-value-design.md`. Cada passo em TDD.

1. **Core:** propriedade `search` no Select.
2. **Runtime:** `select_field.py` com `SelectField` (o menu) e `SearchField` (a busca), os dois com `choice`, `text`, `set_options` e `set_choice`; `search_window.py`; `dialog.search`; `components.Select` com dicionário e `text`.
3. **Studio:** só o `DropdownM2` é redesenhado no canvas; o Preview repassa as teclas ao formulário.
4. **Guia** e conferência num app, no designer e no Preview reais.
