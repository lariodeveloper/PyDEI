# Ambiente Python do projeto (tarefa 2 da 0.2)

## Intenção

Cada projeto PyDEI roda no próprio `.venv`, com as próprias dependências, e não no interpretador do Studio. Isso é a base do Run (tarefa 3) e do language server (tarefa 9), que precisa ver as bibliotecas do projeto (§12). Também resolve a pendência "`uv run` não funciona dentro de um projeto gerado".

Requisitos: RF-017, RF-021, RF-026, spec 0.1 §2.2 (interpretador próprio do projeto, adiado para a 0.2).

## Objetivos

- Ao criar ou abrir um projeto, o Studio garante um `.venv` sincronizado com `uv sync`.
- O `pydei-runtime`, que ainda não está no PyPI, vem dos pacotes do workspace de onde o Studio roda, como dependência editável.
- O Run usa o Python do `.venv` do projeto.
- O interpretador pode ser configurado em `[tool.pydei]` (RF-026).
- Se o ambiente falhar (uv ausente, sync com erro), aparece uma mensagem e a opção de recriar.
- Dentro do projeto, `uv run python src/main.py` funciona.

## Fora do escopo

- Adicionar ou remover dependências do usuário pela interface.
- Levar o `uv` ou o Python junto com o Studio (RNF-013, 0.5).
- Publicar no PyPI (0.5). Quando o runtime for publicado, o `[tool.uv.sources]` deixa de ser gerado.
- Console com a saída do app (tarefa 3).
- Studio instalado fora do workspace (por exemplo, via `pip install pydei-studio`). Nesse caso, não há runtime de onde apontar, e o Studio mostra um erro claro.

## Antiobjetivos

- Alterar bytes do `pyproject.toml` do usuário além do bloco acrescentado.
- Travar a interface enquanto o `uv sync` roda.
- Rodar o app no Python do Studio sem avisar, quando o ambiente do projeto falhou.

## Abordagens consideradas

De onde vem o `pydei-runtime`:

| | Abordagem | Resultado |
|---|---|---|
| a | Caminho local editável, apontando para o workspace do Studio | **Escolhida.** Uma mudança no runtime aparece na hora nos apps de teste. O projeto fica preso à máquina, o que é aceitável até a 0.5. |
| b | Wheels geradas pelo Studio, com `find-links` | Rejeitada. Exige regerar as wheels a cada mudança, e o caminho continua absoluto. |
| c | Publicar `pydei-core` e `pydei-runtime` no PyPI já | Rejeitada para a 0.2. Exige publicar antes de testar cada mudança. Os nomes estão livres hoje (conferido em 2026-12-08). |

Quando o ambiente é criado:

| | Abordagem | Resultado |
|---|---|---|
| A | `uv sync` ao criar e ao abrir o projeto, em segundo plano | **Escolhida.** O ambiente já está pronto no Run e para o language server. |
| B | Só no primeiro Run | Rejeitada. O primeiro Run fica lento, e a tarefa 9 precisaria do ambiente ao abrir de qualquer jeito. |
| — | `uv venv` + `uv pip install -e`, sem tocar no `pyproject.toml` | Rejeitada. `uv run` continuaria falhando, o que quebra o critério de pronto. |

Validado num protótipo descartável: um projeto fora do workspace, com `pydei-runtime = { path = ".../packages/pydei-runtime", editable = true }`, faz o `uv sync` resolver o `pydei-core` pelo `workspace = true` do próprio runtime. Os dois ficam editáveis no `.venv`. O `examples/hello`, que fica dentro da pasta do workspace sem ser membro dele, é tratado pelo uv como projeto independente.

## Design

### Configuração do projeto (`pyproject.toml`)

Um projeto gerado passa a ter:

```toml
[project]
name = "hello"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = ["pydei-runtime"]

[tool.pydei]
main_form = "src/forms/main_window.pydeiform"

[tool.uv.sources]
pydei-runtime = { path = "../../packages/pydei-runtime", editable = true }
```

- **Caminho do runtime:** relativo à raiz do projeto quando os dois estão no mesmo drive, com `/` como separador. Caso contrário, absoluto (no formato POSIX, por exemplo `E:/PyDEI/packages/pydei-runtime`). Com o caminho relativo, o `examples/hello` funciona em qualquer clone do repositório.
- **`[tool.pydei] python`** (opcional, string): é a versão pedida ao uv, por exemplo `"3.12"`, e vira `uv sync --python 3.12`. Sem esse campo, o uv escolhe a versão a partir do `requires-python`. O `Project` ganha o campo `python: str | None`.

### Ao criar ou abrir um projeto

1. **O Studio localiza o runtime** pelo `importlib.util.find_spec("pydei.runtime")`: sobe de `src/pydei/runtime/__init__.py` até a pasta do pacote e confere se o `pyproject.toml` dela tem `name = "pydei-runtime"`. Se não achar, é o caso do Studio instalado fora do workspace: o Studio mostra um erro, e o projeto abre sem ambiente, com o Run desabilitado.
2. **O Studio garante a fonte do runtime no `pyproject.toml`**, com uma função no `pydei.designer` que acrescenta texto ou troca só o caminho. Ela informa o que fez: inseriu, já estava certo, ou corrigiu o caminho.
   - se `tool.uv.sources.pydei-runtime` já existe e aponta para uma pasta cujo `pyproject.toml` tem `name = "pydei-runtime"`, não mexe. O usuário pode ter configurado outra fonte válida;
   - se a chave existe no formato que o Studio grava (`{ path = "...", editable = true }`, numa linha), mas a pasta não existe ou não é o runtime (workspace movido, projeto vindo de outra máquina), troca só o valor do `path` nessa linha. **Decisão minha:** é um valor que o próprio Studio gerencia, e sem trocar o caminho o `uv sync` falharia sempre, sem que o Recreate resolvesse. Qualquer outro formato com caminho inválido vira `ProjectError`, com a linha a corrigir à mão;
   - se `[tool.uv.sources]` existe sem essa chave, insere a linha logo depois do cabeçalho;
   - se não existe, acrescenta o bloco ao final do arquivo, separado por uma linha em branco;
   - preserva BOM, quebras de linha (LF ou CRLF, conforme o arquivo) e todos os outros bytes;
   - se não conseguir com segurança (por exemplo, com `tool.uv.sources` em forma de tabela inline ou de chaves pontilhadas), lança `ProjectError` com a linha a acrescentar à mão.
   O `create_project` grava o bloco direto no `pyproject.toml` novo.
3. **O Studio roda o `uv sync`** (com `--python X` se configurado) em segundo plano (`asyncio.to_thread` + `subprocess.run`), com `cwd` na raiz do projeto. O `uv sync` já atualizado leva menos de um segundo e conserta sozinho um `.venv` com interpretador apagado, então não há detecção separada de "ambiente quebrado": a falha do sync é o sinal.
4. **Na barra de ferramentas, enquanto o sync roda:** um `ProgressRing` pequeno e o texto "Preparing Python environment…". Run fica desabilitado. Ao terminar, o indicador some.

### Erros

| Situação | Comportamento |
|---|---|
| `uv` não está no PATH | Diálogo: "uv was not found. Install it from https://docs.astral.sh/uv/ and reopen the project." Run continua habilitado; clicar nele tenta de novo. |
| `uv sync` termina com erro | Diálogo com as últimas linhas do stderr do uv e os botões **Recreate** e **Close**. Recreate apaga o `.venv` e roda o sync de novo. Close fecha o diálogo; o Run continua habilitado e roda o sync de novo, então nunca executa num ambiente quebrado. (Revisão final: com o Run desabilitado, uma falha passageira, como falta de rede, obrigaria a reabrir o Studio.) |
| Runtime não localizado | Diálogo explicando que o Studio precisa rodar a partir do workspace do PyDEI. Run fica desabilitado. |

Todos os textos ficam em `strings.py`, em inglês.

### Run

- O `pydei-runtime` depende de `flet[desktop]==1.1.4`, e não só de `flet`. Sem o `flet-desktop` no `.venv`, o Flet tenta instalá-lo sozinho na hora de rodar, e no ambiente apontado por `VIRTUAL_ENV`. (Teste manual: o pacote foi para o `.venv` do Studio, e o app quebrou com `No module named 'flet_desktop'`.)
- O app roda com `VIRTUAL_ENV` apontando para o `.venv` do projeto, e não para o do Studio.
- O Run para o app em execução **antes** do sync, porque um app aberto bloqueia arquivos do `.venv` que o uv pode precisar trocar.
- Cliques repetidos no Run durante o sync são ignorados.
- Antes de gravar o `pyproject.toml`, o texto editado é relido com `tomllib` e precisa ser igual ao original com a fonte do runtime trocada; senão, `ProjectError` sem gravar nada (protege contra o cabeçalho aparecer dentro de uma string).
- Antes de cada Run, o Studio roda o `uv sync` de novo. **Decisão minha:** com o ambiente já atualizado, isso leva menos de um segundo, e assim as dependências que o usuário acrescentou à mão no `pyproject.toml` são instaladas, como no `uv run`. Se o sync falhar, o app não executa, e aparece o mesmo diálogo de erro.
- O `AppRunner` recebe o interpretador: `AppRunner(project_root, python: Path)`.
- O Studio passa `venv_python(root)`: `.venv\Scripts\python.exe` no Windows, `.venv/bin/python` nos outros sistemas, isolado numa função.
- O Run não usa mais o `sys.executable`.

### Divisão entre pacotes

- **`pydei.designer`**, sem Flet e com 100% de cobertura (em `project.py` ou num módulo novo, `environment.py`, à escolha de quem implementa):
  - geração e inserção do `[tool.uv.sources]`;
  - leitura do `python` do `[tool.pydei]`;
  - `sync_command(project) -> list[str]`;
  - `venv_python(root) -> Path`.
- **`pydei.studio`:**
  - localizar o runtime;
  - rodar o uv em segundo plano;
  - indicador, diálogos e ligação com o Run.

### `examples/hello`

Abrir o exemplo no Studio acrescenta a fonte com o caminho relativo `../../packages/pydei-runtime`. O `pyproject.toml` atualizado entra no repositório, para que `uv run python src/main.py` funcione num clone novo.

**Decisão minha:** o `uv.lock` do exemplo **não** entra no repositório (fica em `examples/hello/.gitignore`, junto com o `.venv`). Com o runtime editável, o lock muda sempre que as dependências do runtime mudam, e abrir o exemplo deixaria o Git sujo. O `uv sync` normal (sem `--locked`) é o certo para projetos do usuário, porque o lock deles deve acompanhar o `pyproject.toml`.

O Flet do app e o do Studio não divergem: o runtime fixa `flet==1.1.4` e o core fixa o `pydantic`, então só as dependências indiretas podem variar.

## Testes

- **Designer** (unitários, 100%):
  - inserção da fonte nos casos: sem a tabela; tabela sem a chave; chave presente e válida; chave no formato do Studio com caminho inválido (troca o caminho); chave em outro formato com caminho inválido (erro); arquivo CRLF; arquivo com BOM; forma que não dá para editar com segurança;
  - caminho relativo e absoluto (drives diferentes, simulados);
  - `sync_command` com e sem `python`;
  - `venv_python`;
  - leitura de `Project.python`.
- **Studio:**
  - `AppRunner` usando o interpretador recebido;
  - um teste de integração que cria um projeto num diretório temporário, roda o `uv sync` de verdade e confere `import pydei.runtime` com o Python do `.venv`. Esse teste é pulado se o uv não estiver no PATH, e é marcado (`@pytest.mark.slow`, com o marcador registrado no `pyproject.toml` da raiz) para poder ser deixado de fora com `-m "not slow"`. Ele baixa o Flet na primeira vez. No CI, o uv existe e o cache do `setup-uv` reaproveita os downloads.
- **Manual:** criar um projeto novo pelo Studio, ver o indicador, clicar em Run, e rodar `uv run python src/main.py` no terminal.

## Fechamento

- `docs/pendencias.md`:
  - retirar "`uv run` não funciona dentro de um projeto gerado";
  - registrar que o projeto fica preso ao caminho do workspace até a 0.5;
  - registrar o Studio fora do workspace sem runtime.
- Requisitos §23 e spec 0.1 §2.2/§13: registrar a decisão de usar o caminho editável e o `uv sync` ao abrir.
- `TAREFAS02.md`: marcar a tarefa 2 como concluída.

## Pronto quando

- Um projeto novo ganha o seu `.venv`.
- O Run usa esse ambiente.
- `uv run python src/main.py` funciona dentro do projeto e no `examples/hello`.

## Decisões deixadas para quem implementa

- Se o código do designer fica em `project.py` ou num módulo novo.
- Quantas linhas do stderr aparecem no diálogo de erro (sugestão: as últimas 20).
