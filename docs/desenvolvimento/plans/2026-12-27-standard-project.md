# Plano: projeto padrão

**Goal:** a opção "Standard project" cria um projeto com bibliotecas e arquitetura prontas.

**Spec:** `docs/desenvolvimento/specs/2026-12-27-standard-project-design.md`

**Review Focus:** pasta com espaço, acento ou `%`; modelo sem migration; falta de internet; arquivos `.tmpl` ausentes do pacote; mensagem do uv repetida no erro.

1. Testes: arquivos criados; projeto instalado que segue o README; andamento sem repetir o erro; opção ligada.
2. Modelo em `templates/standard/` e `create_project(standard=True)`.
3. `run_sync(on_line=...)`, Console aberto na primeira instalação, opção na tela New Project.
4. Conferir no Studio real e sem internet.
