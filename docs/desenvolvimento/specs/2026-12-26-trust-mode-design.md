# Modo de confiança (tarefa 14, parte 2)

Aprovado pelo dono em 2026-12-26, com a maquete da tela inicial. Requisitos RF-003 e §16.1.

## Objetivo

Abrir um projeto desconhecido, ver e editar tudo, sem que nada dele execute.

## O que executa código de um projeto

| Caminho | Por quê |
|---|---|
| `uv sync` | Constrói dependências; o `pyproject.toml` pode apontar para um pacote local com código de build |
| Run e Debug | O próprio app |
| Language server | O Jedi roda o Python do `.venv`, que executa os `.pth`; o `pylsp` começa na pasta do projeto |
| `uv python list` | O `uv` executa os Pythons que encontra, inclusive o `.venv` da pasta atual |
| Pasta atual do Studio | O Flet prefere `./build/windows/*.exe` ao cliente do PyDEI, e o Windows procura `uv` e `git` nela |

O designer e o preview não importam código do projeto. Guardar e editar arquivos também não.

## Comportamento

- **Pergunta:** na primeira vez que uma pasta é aberta, com Cancel, Open restricted e Trust and open. A resposta fica nas preferências do Studio, por pasta. Cancel volta para a tela inicial, ou fecha o Studio aberto pelo terminal.
- **Projetos criados no Studio** já são confiáveis.
- **Modo restrito:** a primeira, a segunda, a terceira e a quarta linhas da tabela ficam desligadas, e o `pyproject.toml` não é corrigido na abertura. Uma faixa diz o que está desligado, com o botão Trust this project.
- **Confiar pela faixa:** prepara o ambiente e liga tudo, sem reabrir.
- **Revogar:** File > Stop Trusting This Project para o app e o language server e volta ao modo restrito. Fica desligado enquanto o ambiente é preparado.
- **Pasta atual:** o Studio sempre muda para a própria pasta ao iniciar. Vale também para projetos confiáveis, e acaba com o aviso de `build/windows`.

## Abordagens

1. **Uma só trava, `env_usable` (escolhida).** Ela já desliga Run, Debug, `uv sync` e o language server quando o ambiente não serve. O modo restrito é mais um motivo para ela ser falsa.
2. Language server ligado, com o Python do Studio. O servidor começa na pasta do projeto, e um `jedi.py` ali já rodaria. Precisaria de outra pasta de trabalho e de rever cada plugin.

## Fora do escopo

Confiar numa pasta e em tudo dentro dela; assinatura de projetos.
