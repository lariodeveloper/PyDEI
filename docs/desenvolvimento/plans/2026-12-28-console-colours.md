# Plano: cores no Console

Spec: `docs/desenvolvimento/specs/2026-12-28-console-colours-design.md`. Cada passo começa pelo teste.

1. **console_text.py:** `split_styles(line) -> (texto, [(trecho, cor, negrito)])` e `stderr_kind(line, before) -> "err" | "warn" | "out"`.
2. **tracebacks.py:** links `x.py:8: `; `last_link` pula avisos.
3. **theme.py:** verde, amarelo, roxo e ciano, com contraste conferido.
4. **bottom_panel.py:** tipos `warn` e `ok`, trechos coloridos, cópia sem códigos.
5. **main_window.py e database.py:** tipos das linhas e `--tb=short --color=yes`.
6. Guia, pendências, conferência no Studio real e suítes.
