# Plano: DatePicker

**Goal:** um componente para digitar ou escolher uma data, com `datetime.date` no código.

**Spec:** `docs/desenvolvimento/specs/2026-12-27-date-picker-design.md`

**Review Focus:** formatos do Windows com mês por extenso, aspas ou ano primeiro; fuso a leste de Londres; limites invertidos; data digitada e botão clicado sem sair do campo; Esc e Enter com o calendário aberto num Dialog.

1. Core: tipo `Date`, `ComponentSpec` do DatePicker, regra dos limites em `check_props`.
2. Runtime: `dates.py` (formato, idioma, leitura) e `date_field.py` (o controle); renderer, componente, formulário e teclas.
3. Designer e Studio: texto do Inspector, calendário, ícone da paleta, canvas sem foco.
4. Conferir no app e no Studio reais.
5. Guia, pendências, requisitos, especificação e `TAREFAS04.md`.
