# Projeto padrão

Tarefa 17 do `TAREFAS04.md` (RF-001, §5.1). Aprovado pelo dono em 27/12/2026, com uma pasta `db/models/` e um arquivo por modelo.

## Objetivo

Quem escolhe "Standard project" começa com as bibliotecas instaladas e a arquitetura montada para um aplicativo de gestão. A medida é um aplicativo de contas a pagar e a receber: tudo o que ele precisa deve estar lá.

## Fora do escopo

- Telas, login, cadastros e tabelas prontas.
- Leitura de extrato OFX: o `ofxtools` é GPL-3.0 e o `ofxparse` não publica wheel.
- Tela de configuração do projeto, com a lista de bibliotecas para marcar: pendência.

## Bibliotecas

SQLAlchemy, Alembic, cryptography, keyring, httpx, platformdirs, openpyxl, reportlab, Pillow e pytest (só no desenvolvimento). Todas têm licença permissiva e wheel para o Python 3.12 e o 3.14.

- `httpx` em vez de `requests`: o Flet já depende dele, e funciona em `async def`.
- `cryptography` também guarda senhas (Argon2id), sem precisar de outra biblioteca.
- `keyring` guarda os segredos de API no cofre do Windows.

## Abordagens

1. **Pastas vazias e um README.** Menos código nosso, mas a pessoa acerta sozinha a conexão e o Alembic, que é a parte chata.
2. **Pastas já ligadas (escolhida).** Conexão, migrations e senha prontas, sem nenhuma tabela.
3. **Aplicativo financeiro pronto.** Recusada: o objetivo não é entregar telas.

## Decisões

- **Banco:** SQLite em `%LOCALAPPDATA%\<nome>\app.db`. Fica fora do Git e onde um programa instalado pode gravar.
- **Migrations:** `main.py` atualiza o banco ao abrir, também no computador do cliente. As configurações do Alembic ficam no `pyproject.toml`.
- **Modelos:** um arquivo por modelo em `db/models/`, todos carregados sozinhos. Esquecer um import geraria uma migration vazia sem aviso.
- **Testes do projeto:** um confere a senha e outro falha quando um modelo mudou sem migration.
- **Instalação:** a que o Studio já fazia ao abrir. O Console abre na primeira vez e mostra o que o uv faz. Se falhar, o projeto continua criado e o Run tenta de novo.
- **Licença:** os arquivos do modelo são MIT-0, porque vão dentro do aplicativo da pessoa.

## Testes

Um teste cria o projeto numa pasta com espaço e `%`, instala, importa todas as bibliotecas, roda os testes do projeto e segue o README: cria o modelo, gera a migration, grava e lê.
