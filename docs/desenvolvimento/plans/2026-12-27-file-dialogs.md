# Escolher arquivos e pastas: plano

**Spec:** `docs/desenvolvimento/specs/2026-12-27-file-dialogs-design.md`

1. **runtime:** `save_window.py` (a janela do Windows: `ask(title, name, folder, window) -> str | None`) e `files.py` (as oito funções), exportadas em `pydei.runtime`. Testes em `test_files.py`, com o `FilePicker` e o `comdlg32` trocados.
2. Conferência num aplicativo real, com as janelas do Windows: cancelar, escolher, substituir, de dentro de um Dialog.
3. Guia, documentos e todas as suítes nas duas versões do Python.
