# Plano: configuração do projeto

**Goal:** menu Project > Project Settings… com os dados do aplicativo e as bibliotecas.

**Spec:** `docs/desenvolvimento/specs/2026-12-27-project-settings-design.md`

**Review Focus:** aspas e barras nos textos; arquivo com BOM e CRLF; `pyproject.toml` ou `main.py` com mudanças não salvas numa aba; falha do uv no meio; imagem inválida.

1. `designer/environment.py`: `set_texts` para qualquer tabela, com escape.
2. `designer/settings.py`: `AppInfo`, bibliotecas presentes, comandos do uv, quem importa, linhas do `main.py`.
3. Projeto novo: título e `product` com o nome da pasta.
4. Runtime: `window.icon` com `assets/icon.ico`.
5. Studio: `app_icon.py`, `edit_libraries`, `project_settings.py` (diálogo e gravação), menu.
6. Conferir no Studio real: ícone na barra de tarefas, instalar, remover, falha sem internet.
7. Guia, pendências, requisitos, especificação e `TAREFAS04.md` com as tarefas 19 e 20 novas.
