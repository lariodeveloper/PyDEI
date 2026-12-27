# Projeto customizado

Tarefa 18 do `TAREFAS04.md` (RF-001, §5.1). Aprovado pelo dono em 27/12/2026, com a lista numa área rolável, porque ela pode crescer muito.

## Objetivo

A pessoa escolhe quais das bibliotecas padrão entram no projeto, e ele vem só com elas.

## Fora do escopo

- Marcar bibliotecas num projeto que já existe: fica para a tela de configuração do projeto (pendência).

## Comportamento

- **Custom project** abre a lista na mesma janela. O título e o botão **Choose folder…** ficam fixos; só a lista rola.
- Tudo começa desmarcado: quem quer tudo tem o projeto padrão.
- **Database** (SQLAlchemy e Alembic) marca e trava **App folders** (platformdirs), porque o banco fica na pasta de dados do usuário. Ao desmarcar, App folders volta ao que a pessoa tinha escolhido.
- As pastas `forms`, `components`, `services`, `reports` e `assets` vêm sempre. `db/`, `services/passwords.py` e `tests/` só com a biblioteca deles.
- O `README.md` fala só do que está no projeto.
- O `httpx` e o Pillow podem ser instalados mesmo desmarcados, porque o Flet e o reportlab dependem deles. Nesse caso não entram no `pyproject.toml`.

## Abordagens

1. **Um modelo só, com trechos condicionais (escolhida).** O projeto padrão é o customizado com tudo marcado, então os dois não se separam com o tempo.
2. **Criar o padrão e apagar o que não foi marcado.** Precisaria editar código já gerado.
3. **Um motor de modelos (Jinja2).** Uma dependência nova para dois marcadores.

## Testes

- As 512 combinações, montadas na memória: os imports, o `pyproject.toml` e o README só têm o que foi marcado.
- Três combinações instaladas de verdade, no Python 3.12 e no 3.14.
- A tela: marcar, travar e soltar App folders, criar o projeto.
