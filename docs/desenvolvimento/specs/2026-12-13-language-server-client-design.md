# Cliente do language server (tarefa 9)

Tarefa 9 de `TAREFAS02.md`. Requisitos: RF-016, RNF-014, §12 dos requisitos ("o language server deverá rodar em processo separado do Studio e usar o interpretador e o ambiente virtual do projeto").

## Intenção

As tarefas 10 a 12 (diagnósticos, autocomplete, ir para definição) precisam de um `pylsp` vivo e sincronizado com o que está nas abas. Esta tarefa entrega só essa base: o Studio inicia o `pylsp` para o projeto aberto, mantém os documentos sincronizados com as abas, recupera-se quando o processo cai e encerra o processo junto com o Studio. Nada novo aparece na tela, além de uma linha no console quando o servidor cai.

**Pronto quando:** o Studio inicia o `pylsp` para o projeto aberto, mantém os documentos sincronizados com as abas e se recupera quando o processo cai.

## Objetivos, não objetivos, anti-objetivos

- **Objetivos:**
  - ciclo de vida do processo: iniciar, reiniciar e encerrar;
  - sincronização dos documentos: `didOpen`, `didChange` incremental, `didSave` e `didClose`;
  - um método de pedido genérico, que as tarefas 10 a 12 vão usar.
- **Não objetivos:**
  - diagnósticos, autocomplete e definição (tarefas 10 a 12);
  - pyflakes e qualquer plugin de análise (tarefa 10);
  - modo restrito (0.4).
- **Anti-objetivos:**
  - instalar qualquer coisa no `.venv` do projeto;
  - travar o Studio esperando o `pylsp`, seja ao iniciar, ao digitar ou ao fechar;
  - entrar num laço de reinícios quando o `pylsp` cai sempre.

## Abordagens consideradas

**Onde o `pylsp` roda.** O usuário escolheu a opção A.

- **A (escolhida): no ambiente do Studio.**
  - O `python-lsp-server` vira dependência do `pydei-studio`, e o processo é `sys.executable -m pylsp`.
  - A configuração `pylsp.plugins.jedi.environment` recebe o Python do `.venv` do projeto (`venv_python(root)`). Assim o Jedi enxerga as bibliotecas instaladas no projeto, que fica limpo.
  - O `pylsp` só carrega plugins (entry points) do ambiente do Studio, nunca do projeto.
- **B: no `.venv` do projeto.**
  - Mistura ferramentas com as dependências do app, que vão junto no empacotamento.
  - Carrega plugins do projeto.

**Como conversar.** O usuário escolheu a opção 1.

- **1 (escolhida): `python-lsp-jsonrpc`** (MIT, dependência do próprio `pylsp`).
  - `JsonRpcStreamReader` e `JsonRpcStreamWriter` cuidam do enquadramento.
  - `Endpoint` liga cada resposta ao seu pedido (devolve um `concurrent.futures.Future`) e despacha as notificações.
  - Usa threads, e não `asyncio`.
- **2: cliente próprio mínimo.** Refaz o que a opção 1 já entrega testado.
- **3: `pygls`** (Apache-2.0). Traz três dependências novas e muito mais do que o necessário.

**Sincronização das edições.** Escolha minha, apresentada ao usuário: incremental (`TextDocumentSyncKind.Incremental`).

- O Monaco já entrega cada edição como intervalo mais texto, em unidades UTF-16, que são o padrão do LSP.
- Enviar o arquivo inteiro a cada tecla pesaria nos arquivos grandes.

## Desenho

### `pydei.studio.lsp` (sem Flet)

Este módulo fica junto de `runner.py` e `environment.py` e segue o mesmo padrão. Não importa `flet`.

```python
class LanguageServer:
    def __init__(
        self,
        root: Path,
        python: Path,                      # Python do .venv do projeto (Jedi)
        on_notification: Callable[[str, dict], None] = lambda method, params: None,
        on_status: Callable[[str], None] = lambda message: None,
        command: list[str] | None = None,  # padrão: [sys.executable, "-m", "pylsp"]
    ) -> None: ...
    def start(self) -> None: ...           # não bloqueia
    def stop(self) -> None: ...            # shutdown + exit; mata a árvore depois do prazo
    def open(self, uri: str, text: str) -> None: ...
    def change(self, uri: str, changes: list[dict]) -> None: ...  # eventos de conteúdo LSP
    def save(self, uri: str) -> None: ...
    def close(self, uri: str) -> None: ...
    def rename(self, old_uri: str, new_uri: str) -> None: ...     # close + open com o texto guardado
    def request(self, method: str, params: dict) -> Future: ...   # para as tarefas 10 a 12
    def text(self, uri: str) -> str | None: ...                   # o que o servidor deveria ter

def apply_changes(text: str, changes: list[dict]) -> str: ...     # posições LSP em UTF-16
```

**Documentos.**
- O cliente guarda, para cada documento aberto, o texto atual e um contador de versão.
- `change` aplica as edições ao texto guardado com `apply_changes`, incrementa a versão e envia o `didChange`.
- O texto guardado é o que permite reabrir tudo depois de um reinício sem perguntar nada ao editor. Também permite que os testes conferirem que o editor e o cliente concordam.
- `open` de um uri já aberto substitui o texto: envia `didClose` e depois `didOpen`.
- `change`, `save` e `close` de um uri desconhecido são ignorados.
- O cliente registra os documentos mesmo com o servidor parado ou reiniciando, e manda o `didOpen` deles quando o servidor fica pronto.

**Início.**
1. Abre o processo com `cwd=root` e stdin/stdout em pipe. O stderr vai para um buffer com as últimas 50 linhas.
2. Uma thread de leitura alimenta o `Endpoint`.
3. Envia o `initialize` com:
   - `processId` do Studio;
   - `rootUri` do projeto e `workspaceFolders`;
   - capacidades de cliente mínimas: `textDocument.synchronization` com `didSave`.
4. Ao receber a resposta, envia `initialized` e depois `workspace/didChangeConfiguration` com `{"pylsp": {"plugins": {"jedi": {"environment": str(python)}}}}`.
5. Manda o `didOpen` de todos os documentos registrados.

Até esse ponto, `request` devolve um `Future` que só é resolvido depois do `initialize`. As notificações de documento enviadas antes disso já estão refletidas no texto guardado e não precisam ser repetidas.

**Queda e reinício.**
- Quando o processo termina sem `stop()`, o cliente:
  1. falha os `Future` pendentes com `ServerStopped`;
  2. chama `on_status` com uma linha curta e o código de saída;
  3. reinicia depois de 1 s.
- **Limite:** três quedas em 60 s fazem o cliente desistir até o próximo `start()` explícito. Nesse caso, `on_status` recebe a mensagem de desistência com as últimas linhas do stderr.
- Um `start()` com o servidor já rodando reinicia o servidor. Depois de cada `uv sync` bem-sucedido, o Studio chama `ensure(carimbo)`, que só (re)inicia quando o servidor não está rodando ou quando o carimbo do ambiente mudou (datas de `pyproject.toml`, `uv.lock` e `.venv/pyvenv.cfg`). Assim o Jedi vê dependências novas sem reiniciar a cada Run, que também sincroniza. *Mudado na revisão final.*
- Todas as mensagens ao servidor passam por uma fila e uma thread de escrita por execução, e o `shutdown`/`exit` do `stop()` roda numa thread com prazo. Um servidor que para de ler a entrada nunca trava a digitação nem o fechamento. *Acrescentado na revisão final.*

**Encerramento.**
- `stop()` envia `shutdown`, espera até 2 s pela resposta, envia `exit` e espera até 2 s pelo fim do processo.
- Se o processo não terminar, `stop()` chama `kill_tree` (de `runner.py`).
- `stop()` nunca lança exceção e não dispara reinício.

**Threads.**
- `on_notification` e `on_status` são chamados na thread de leitura ou na de espera. Quem consome leva as chamadas para o loop do Flet.
- Um lock protege os documentos e o estado do processo.

### Editor (`pydei-editor`)

- **`index.html`:** cada modelo criado recebe `model.onDidChangeContent`, que posta `{type: 'edit', uri, changes}`.
  - Cada mudança vira `{range: {start: {line, character}, end: {line, character}}, text}`, com linhas e colunas do Monaco convertidas para base 0. As colunas do Monaco já são UTF-16.
  - Isso inclui o carregamento do disco (`replacing`) e as inserções do designer: o servidor precisa ver todo conteúdo novo.
  - A assinatura é por modelo, e não pelo `ed.onDidChangeModelContent`, porque uma aba em segundo plano também muda, por exemplo no recarregamento ou na inserção feita pelo designer.
- **Dart (`extension.dart`):** repassa `edit` como o evento `edit`, com `{"uri", "changes"}`.
- **`CodeEditor`:** ganha `on_edit` e documenta o formato do evento.
- Recompilar o cliente com `scripts/build_client.py`.

### Studio

- **`Studio`:** ganha o campo `lsp: LanguageServer | None`. `Studio.close()` chama `lsp.stop()` antes de destruir as janelas.
- **`main_window`:**
  - cria o `LanguageServer` com `venv_python(project.root)`;
  - chama `start()` depois de cada `prepare_env` bem-sucedido. Sem um `.venv` usável, o servidor não inicia;
  - `on_status` escreve uma linha `info` no console, pelo mesmo caminho do runner.
- **`EditorArea`:** só os documentos com `language_for(name) == "python"` vão para o servidor.

  | Ação no editor | Chamada ao servidor |
  |---|---|
  | `open` (documento novo) | `lsp.open(uri, file.text)` |
  | `on_edit` | `lsp.change(uri, changes)` |
  | `save` bem-sucedido | `lsp.save(uri)` |
  | `close`, aba de visualização substituída, `deleted` | `lsp.close(uri)` |
  | `renamed` | `lsp.rename(old, new)`; vira só `close` ou só `open` quando a linguagem deixa ou passa a ser Python |

  O recarregamento do disco não precisa de chamada própria: chega como `edit`.
- **Strings novas em `strings.py`:** `lsp_restarting` ("Language server stopped (exit {code}); restarting.") e `lsp_gave_up` ("Language server keeps stopping; code intelligence is off until the project is synced again.").

### Dependências

- `pydei-studio` passa a depender de `python-lsp-server` (MIT).
- Vêm junto, todos de licença permissiva:
  - `python-lsp-jsonrpc` (MIT);
  - `jedi` e `parso` (MIT);
  - `pluggy` (MIT);
  - `docstring-to-markdown` (MIT);
  - `ujson` (BSD, com wheels);
  - `black` (MIT, exigido pelo `pylsp` 1.15).
- Nenhum extra é instalado. O pyflakes entra na tarefa 10.
- Testado na brainstorming: `pylsp` 1.15.0 com Jedi 0.20.2 completa `os.pa` no Python 3.12 e no 3.14.

## Testes

- **`apply_changes`:**
  - inserção, remoção e substituição de várias linhas;
  - quebras de linha `\n`, `\r\n` e `\r`, contadas como o LSP conta;
  - caracteres fora do BMP (emoji ocupa 2 unidades UTF-16);
  - mudança sem `range` (texto inteiro).
- **Servidor falso:** um script Python nos testes, usando o `python-lsp-jsonrpc`.
  - Ele responde `initialize` e `shutdown`, grava num arquivo JSON-lines cada mensagem recebida e morre quando recebe um `didOpen` cujo uri contém `crash`.
  - **Casos cobertos com ele:**
    - a ordem `initialize` → `initialized` → configuração com o caminho do Jedi → `didOpen`;
    - versões crescentes no `didChange`;
    - `didSave`, `didClose` e `rename`;
    - os documentos reabertos depois de uma queda;
    - a desistência após três quedas;
    - `stop()` encerrando um servidor que ignora o `shutdown` (morto depois do prazo);
    - os `Future` pendentes falhando na queda.
- **Integração com o `pylsp` real** (um teste): abrir um documento e pedir `textDocument/completion` para `import os\nos.pa`, esperando `path`.
- **Editor:** teste do `CodeEditor` para `on_edit`, no padrão dos testes de controle existentes.
- **`EditorArea`:** testes com um `LanguageServer` falso registrando as chamadas, nos casos abrir, editar, salvar, fechar, renomear e apagar, além de um arquivo que não é Python.
- **Verificação manual:**
  - abrir um projeto e conferir que o processo `pylsp` existe;
  - matar o processo pelo Gerenciador de Tarefas e ver a linha no console e o reinício;
  - fechar o Studio e conferir que não sobra processo.

## Segurança e pendências a registrar

- **Modo restrito (0.4).** Na opção A, o `pylsp` não carrega plugins do projeto. Mas o Jedi executa o Python do `.venv` do projeto para descobrir o `sys.path`, e isso roda os arquivos `.pth` do projeto. O modo restrito precisa desligar `jedi.environment` ou o próprio servidor.
- **Studio empacotado (0.5).** `sys.executable -m pylsp` supõe um Python comum. O instalador precisa resolver como abrir o `pylsp`.
- **Arquivos fora das abas.** Arquivos que mudam no disco sem estar abertos chegam ao Jedi pelo disco, sem `didChangeWatchedFiles`. Isso basta por enquanto.

## O que fica para quem constrói

- Nomes internos e a organização das threads dentro de `LanguageServer`.
- O formato exato do script do servidor falso.
- Se o `on_status` reaproveita `bottom.write("info", ...)` direto ou passa por uma função pequena em `main_window`.
