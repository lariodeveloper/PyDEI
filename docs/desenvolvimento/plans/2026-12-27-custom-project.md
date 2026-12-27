# Plano: projeto customizado

**Goal:** a opção "Custom project" cria um projeto só com as bibliotecas marcadas.

**Spec:** `docs/desenvolvimento/specs/2026-12-27-custom-project-design.md`

**Review Focus:** nenhuma biblioteca marcada; código que importa o que não foi marcado; desmarcar Database; lista maior que a janela.

1. `libraries.py`: `LIBRARIES`, `with_needed`, `project_files`, com o teste das combinações.
2. Trechos condicionais no modelo e `create_project(libraries=...)`.
3. Tela com a lista rolável em `start_screen.py`.
4. Conferir no Studio real, também com uma lista longa.
