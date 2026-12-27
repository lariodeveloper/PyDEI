# Table: ordenar, formatar, colorir, marcar várias e paginar: plano

Spec: `docs/desenvolvimento/specs/2026-12-27-table-list-design.md`. Cada passo em TDD.

1. **Core:** `format` e `decimals` nas colunas; `multi_select`, `page_size` e `on_check` na Table.
2. **Runtime:** `cells.py` com `cell_text(value, column)` e `in_order(values, column, down)`; `TableView` com `order`, `shown` e `checked`; `row_color` e `checked_rows` em `components.Table`.
3. **Studio:** formato e casas decimais em `pick_columns`; exemplos com o tipo da coluna no canvas e no Preview.
4. **Guia** e conferência num app, no designer e no Preview reais.
