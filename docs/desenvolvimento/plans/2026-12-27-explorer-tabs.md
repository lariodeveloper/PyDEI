# Plano: Explorer, abas e fim do depurador

Spec: `docs/desenvolvimento/specs/2026-12-27-explorer-tabs-design.md`. Cada passo começa pelo teste.

1. `TabSet.folder_of(tab) -> str` e a aba com a pasta e a dica (`test_tabs.py`, `test_editor_area.py`).
2. `Explorer.click(path)`, `Explorer.press(key) -> bool`, `Explorer.focus()`; `on_open_file(path, edit)` no lugar de `on_open_file(path)`; `new_item` abre o arquivo (`test_explorer.py`).
3. `ask_text`: Esc cancela e o nome vem selecionado. `CodeEditor.focus` não falha antes de o editor carregar (`test_control.py`).
4. `Debugger._on_event`: `terminated` pede `disconnect`, antes do teste de sessão atual (`test_debugger.py`, com o debugpy real).
5. `ALWAYS_HIDDEN` com os caches (`test_files.py`).
6. Conferir no Studio real: clique, F2, Esc, duplo clique, arquivo novo e abas. Guia, pendências e suítes.
