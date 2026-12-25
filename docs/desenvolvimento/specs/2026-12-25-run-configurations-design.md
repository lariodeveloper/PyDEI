# Configurações de execução (0.3, tarefa 9)

Requisitos §13.1, RF-017, RF-026. Resolve a pendência "Configurações de execução com nome".

## Objetivo

Guardar formas de executar o app, com arquivo, argumentos, variáveis e pasta, que valem para o Run, o Debug e o Restart.

## Abordagens para guardar

- **`pyproject.toml`, com valores locais** (**escolhida**): a configuração fica no projeto, e o valor das variáveis marcadas como locais fica nas preferências do Studio.
- Tudo no `pyproject.toml`: uma senha iria para o Git.
- Variáveis num `.env`: mais um arquivo, que precisa ficar fora do Git.

## Formato

```toml
[[tool.pydei.run]]
name = "Demo data"
file = "src/main.py"
args = "--demo 5"
folder = "data"
env = { DEBUG = "1" }
local_env = ["API_KEY"]
```

- Só `name` é obrigatório; o padrão de `file` é `src/main.py`. O que está vazio não é escrito.
- `args`: separados por espaços; aspas duplas juntam palavras, e a `\` não tem sentido especial.
- `folder`: a pasta de trabalho, a partir da pasta do projeto, que é o padrão.
- Ao salvar, só os blocos `[[tool.pydei.run]]` são reescritos, e só se algo mudou. O resultado é relido e comparado antes de gravar; se não der para editar com segurança (por exemplo, `run = [...]` numa linha), aparece um erro e nada é gravado.

## Valores locais

- Preferência `run_env` por projeto, em texto puro, sem criptografia.
- Variável nova já vem marcada como local, para uma senha não ir para o Git por esquecimento.
- Sem valor neste computador, a variável não é passada ao app, e o Console avisa.

## Barra

Uma lista só: configurações, arquivos (executados sem argumentos, como antes) e "Edit Configurations…", também no menu Run. A escolha é lembrada em cada projeto (preferência `run_target`); se não existir mais, volta para o `src/main.py`.

## Janela

Lista à esquerda, campos à direita, New, Delete, Save e Cancel. Nada é gravado antes do Save. Um erro aparece na própria janela, sem perder o que foi digitado.

## Partes

- `pydei.designer.run_config`: `RunConfig`, `load_run_configs`, `save_run_configs`, `check_run_configs`, `split_args`.
- `AppRunner.args`, `.env`, `.folder`.
- `pydei.studio.run_targets`: a escolha e os valores locais, sem Flet.
- `pydei.studio.run_dialog`: a janela.
