# Menu Database e Run Tests

Tarefa 28b do `TAREFAS04.md`. Aprovado em 2026-12-27: o dono não quis usar um terminal para rodar o Alembic.

## Objetivo

Criar models e migrações e rodar os testes sem sair do Studio.

## Decisões

1. O menu **Database** fica ao lado de Project e só aparece em projetos com as pastas do projeto padrão (`src/db/models` e `src/db/migrations/env.py`).
2. **New Model** cria `src/db/models/<nome>.py` só com a chave primária e o abre. Não roda código, então funciona no modo restrito e com o app aberto.
3. **Create Migration** salva os arquivos, roda `upgrade head` (o Alembic compara os models com o banco, que precisa estar em dia), `check` e `revision --autogenerate`. Sem mudanças, avisa e não cria um arquivo vazio.
4. **Update Database** roda `upgrade head`. O app também faz isso ao abrir.
5. **Undo Last Migration** desfaz a última e manda o arquivo para a Lixeira. Se ela já está no banco, a pergunta avisa da perda dos dados e do cuidado com computadores que já a receberam.
6. **Migration History** lista no Console.
7. Os itens que usam o banco ficam desligados com o app rodando, no modo restrito e enquanto o ambiente é preparado. Um erro do Alembic vai inteiro para o Console.
8. **Run > Run Tests** roda `pytest --tb=native` no lugar do app: Stop funciona, e os arquivos e linhas dos erros são links do Console.

## Alternativas

- **Só atalhos para os comandos do Alembic:** a pessoa precisaria saber a ordem (`upgrade` antes de `revision`).
- **Chamar o Alembic dentro do Studio:** rodaria código do projeto no processo do Studio. Ele roda no Python do projeto.

## Fora

Painel lateral Database e terminal (pendências).
