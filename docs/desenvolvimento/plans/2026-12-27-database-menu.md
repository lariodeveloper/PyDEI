# Plano: menu Database e Run Tests

Spec: `docs/desenvolvimento/specs/2026-12-27-database-menu-design.md`. Cada passo começa pelo teste.

1. **designer:** `database.py` com `has_database(root)`, `migrations_dir(root)` e `create_model(root, table) -> Path`.
2. **studio:** `database.py` com `run_alembic(...) -> (código, texto)` e `DatabaseMenu`, testado com um Alembic simulado que responde o que o real escreveu.
3. **studio:** `AppRunner.start(module=...)` e o item Run Tests.
4. **main_window:** o menu, e o ambiente ocupado enquanto um comando roda.
5. README do projeto padrão, guia, conferência no Studio real com o Alembic, pendências e suítes.
