# NumberField: plano

Spec: `docs/desenvolvimento/specs/2026-12-27-number-field-design.md`. Cada passo em TDD.

1. **Core:** tipo `Number`, `ComponentSpec("NumberField")`, `_check_number` e a regra dos limites em `check_props`.
2. **Designer:** `set_props` tira o `value` que ficou fora de um limite novo.
3. **Runtime:** `typed_field.TypedField`, tirado do `DateField`; `numbers.py` (`separators`, `rounded`, `number_text`, `parse_number`); `number_edit.NumberEdit`; `components.NumberField`.
4. **Studio:** ícone na paleta. O Inspector usa o campo de texto comum.
5. **Guia** e conferência num app e no Studio reais.
