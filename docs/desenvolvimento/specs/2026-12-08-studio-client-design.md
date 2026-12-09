# Cliente do Studio com extensões próprias — design

Tarefa 4.1 do `TAREFAS02.md`. Decorre da decisão da tarefa 4 (`2026-12-08-editor-validation-design.md`): o editor do PyDEI é o **Monaco num WebView2**, dentro de uma extensão Flet própria.

## Intenção

Transformar o protótipo do Monaco em peça de verdade do PyDEI. O Studio passa a abrir num cliente Flet compilado que traz o editor, e o `uv run pydei-studio` continua sendo o ciclo do dia a dia. As tarefas seguintes (6, 7, 10, 11 e 12) constroem sobre essa base.

## Objetivos

- Um pacote novo no workspace, **`pydei-editor`** (MIT, módulo `pydei.editor`), com o controle Flet do editor em Python, o lado Dart da extensão e a ponte de mensagens Python ↔ JavaScript.
- Um **script de build do cliente**, rodado na máquina de quem desenvolve, que baixa o Monaco numa versão fixa e verificada e compila o cliente com `flet build windows`.
- O **Studio abrindo no cliente compilado**, com aviso claro quando o cliente não existe.
- Uma **tela de teste do editor** (`python -m pydei.editor.demo [arquivo]`), já que o Studio só ganha abas de código na tarefa 6.
- Um **guia de operação** em português, `docs/operacao/monaco.md`, que ensina a verificar a versão do Monaco e a compatibilidade, e a atualizar o Monaco.
- Fechar as pendências da tarefa 4 que são desta tarefa.

## Fora do objetivo

- Abas, abrir e salvar arquivos no Studio (tarefa 6). Busca (7). LSP (9 a 12).
- Baixar o cliente pronto de uma release do GitHub, ou compilá-lo no CI: fica para a 0.5, junto com o empacotamento.
- Linux e macOS.

## Antiobjetivos

- O editor depender de rede em tempo de execução (CDN ou similar).
- O Monaco guardado no git.
- Um clone novo do repositório quebrar `uv sync` ou `uv run pytest` por falta do cliente ou do Monaco. Só o editor fica indisponível, e o Studio avisa.
- Código de produto que importa `flet` entrar em `pydei.core` ou `pydei.designer`.

## Decisões tomadas com o dono

1. **O cliente é compilado localmente por um script** (opção A). Baixar de uma release fica para a 0.5.
2. **Pacote novo `pydei-editor`**, do qual o `pydei-studio` depende.
3. **O Monaco é baixado pelo script de build** (opção B): pacote `monaco-editor` do registro npm, versão fixa (0.58.0), hash de integridade conferido, extraído numa pasta ignorada pelo git dentro do pacote.
4. **A tela de teste substitui, nesta tarefa, o "editor dentro do Studio"** do "Pronto quando" original. O Studio só precisa abrir no cliente novo.
5. **Guia `docs/operacao/monaco.md`** em português, publicado no site (menu "Operação").

## Abordagens consideradas

- **Como o cliente chega à máquina.** A) compilado localmente por um script ← **escolhida**. B) compilado no CI e baixado de uma release: dispensa o Flutter local, mas cada mudança no Dart vira uma release, e o CI fica pesado.
- **Como o Monaco entra.** A) guardado no git (18 MB por versão no histórico). B) baixado pelo script, com versão fixa e hash ← **escolhida**. C) guardado recortado (só núcleo e Python): frágil, porque a 0.58 carrega sob demanda arquivos com hash no nome.
- **Onde fica a extensão.** Dentro do `pydei-studio` (o wheel ganharia uma pasta `flutter/` solta, e o build do cliente instalaria o Studio inteiro) ou **num pacote próprio** ← **escolhida**: o cliente só instala o que precisa, e a fronteira fica clara.

## Desenho

### Pacote `packages/pydei-editor`

- `src/pydei/editor/control.py`: o controle Flet `CodeEditor` (`@ft.control("PydeiCodeEditor")`).
- `src/pydei/editor/monaco/`: o Monaco extraído pelo script (**ignorado pelo git** e excluído do wheel).
- `src/pydei/editor/web/index.html`: a página que carrega o Monaco (`vs/loader.js`) e implementa o lado JavaScript da ponte.
- `src/pydei/editor/client.py`: encontrar o cliente compilado e o Monaco, sem Flet (testável).
- `src/pydei/editor/demo.py`: a tela de teste.
- `flutter/pydei_editor/`: a extensão Dart (`Extension extends FletExtension`) sobre o `webview_flutter_windows` com versão exata (1.3.2 na tarefa 4).
- Wheel: `packages = ["src/pydei", "flutter"]`, como o protótipo. Licença MIT.
- O `pydei-studio` passa a depender de `pydei-editor`.

### Controle `CodeEditor` (API mínima desta tarefa)

Fica só o que a tarefa 6 vai precisar com certeza; o resto entra com quem usa.

- Propriedades:
  - `value: str`, o texto inicial;
  - `dark: bool`, o tema `vs-dark`/`vs`;
  - `read_only: bool`;
  - `shortcuts: list[str]`, atalhos que o Monaco repassa ao Python, porque o Flutter não vê teclas com o WebView em foco (tarefa 4).
- Eventos:
  - `on_ready`;
  - `on_change`: só avisa que o texto mudou, com um número de versão, sem mandar o texto;
  - `on_shortcut` (qual atalho).
- Métodos assíncronos:
  - `get_value() -> str`;
  - `set_value(text)`;
  - `focus()`.
- O lado Dart envolve o WebView num `Focus`, que chama `focus()` do controlador quando o editor recebe foco pelo Tab. Isso fecha o achado "o Tab não entra no editor".
- **Ponte:**
  - JSON em texto nos dois sentidos, porque dicionários em eventos `ControlEventHandler` perdem as chaves (tarefa 4).
  - Do Python para o JavaScript: um método Flet repassa a mensagem ao `postWebMessage`. As requisições levam um `id` e voltam como `reply` (protocolo do protótipo).
  - Do JavaScript para o Python: `chrome.webview.postMessage` → Dart → um único evento Flet com o JSON.
- **Acessibilidade:** `accessibilitySupport: 'on'` fixo, porque dentro do WebView2 em textura o Monaco não detecta o leitor de tela sozinho. Dar à página um `<title>` e ao editor um `ariaLabel` ("Code editor"), vindo de `strings.py` quando usado pelo Studio, para que o Narrador não anuncie o rótulo padrão do Monaco.
- O Monaco é servido pelo host virtual `https://pydei.editor/`, a partir de uma pasta local (`addVirtualHostNameMapping`), com CSP `default-src 'self'`. A pasta é passada pelo Python como propriedade.
- **CRLF e BOM:** o controle não trata codificação. Quem abre o arquivo (tarefa 6) tira o BOM e o repõe.

### Script de build: `scripts/build_client.py`

Rodado com `uv run python scripts/build_client.py [--force]`. Passos:

1. **Monaco:** lê a versão e o hash fixados em `packages/pydei-editor/monaco.json` (`{"version": "0.58.0", "integrity": "sha512-..."}`). Se `src/pydei/editor/monaco/VERSION` já contém essa versão, pula. Senão:
   - baixa `https://registry.npmjs.org/monaco-editor/-/monaco-editor-<versão>.tgz`;
   - confere o SHA-512 contra `integrity`, e aborta se não bater;
   - extrai só `package/min/vs`, `package/LICENSE` e `package/ThirdPartyNotices.txt`;
   - grava o `VERSION`.
2. **Cliente:** calcula uma "impressão" (hash) dos arquivos do `flutter/`, do `pubspec.yaml` e do projeto do cliente. Se for igual à gravada em `build/studio-client/.stamp` e não houver `--force`, pula. Senão:
   - apaga `build/site-packages` e `build/flutter-packages` do projeto do cliente (armadilha da tarefa 4);
   - roda `flet build windows`;
   - copia `build/windows/` para `build/studio-client/` na raiz do repositório e grava a impressão.
3. Mensagens claras para os pré-requisitos ausentes: Build Tools com C++ e Modo de Desenvolvedor.

As partes sem efeito colateral (ler `monaco.json`, conferir integridade, calcular a impressão, decidir se pula) ficam em funções testadas com pytest. Download e `flet build` não entram nos testes.

**Projeto do cliente:** `packages/pydei-editor/client/` (`pyproject.toml` com `flet==1.1.4` e `pydei-editor` por caminho, e `src/main.py` mínimo). Só serve para gerar o executável.

### Studio usando o cliente

- `pydei.editor.client.find_client() -> Path | None` devolve a pasta do cliente compilado (`<raiz do workspace>/build/studio-client/`), ou `None`.
- O `__main__` do Studio aponta o `flet_desktop` para esse executável **antes** do `ft.run`. O `FLET_VIEW_PATH` espera um `flet.exe`. Cabe a quem constrói escolher como cumprir isso: nomear o projeto do cliente de modo que o executável se chame `flet.exe`, ou copiar/renomear. **Precisa ser verificado**, porque a tarefa 4 só testou a busca por `build/windows` na pasta atual.
- Sem cliente: o Studio abre no cliente padrão e escreve no terminal uma linha dizendo como gerar o cliente (`scripts/build_client.py`). Sem Monaco baixado: o mesmo aviso. Nesta tarefa o Studio ainda não usa o editor, então nada quebra.

### Tela de teste

`uv run python -m pydei.editor.demo [arquivo]`:
- abre uma janela com o `CodeEditor` carregando o arquivo (padrão: um exemplo embutido);
- tem botões para alternar o tema, ler o texto de volta (mostrando o tamanho e se tem CRLF), e um campo Flet para testar a troca de foco pelo Tab;
- registra em `on_shortcut` o Ctrl+S configurado.

É a tela usada nos testes manuais abaixo.

### Pendências da tarefa 4 fechadas aqui

| Pendência | Como |
|---|---|
| Leitor de tela | Teste do dono com o Narrador na tela de teste (2026-12-09). Primeira rodada: o `TextField` do Flet é lido normalmente e as linhas do editor são lidas ao mover com as setas, mas ao entrar no editor o Narrador falava por muito tempo palavras de código e não anunciava "Code editor". Causa: com `accessibilitySupport: 'on'`, o Monaco 0.58 sobe o `accessibilityPageSize` para 500 linhas. Com `accessibilityPageSize: 10` e `role="application"` + `aria-label` no contêiner (segunda rodada): a leitura longa sumiu; ao entrar, o Narrador diz "inserir, inglês, ..." (campo de edição e troca de idioma da página, `lang="en"`), ainda **sem** "Code editor"; as linhas continuam sendo lidas. **A decisão da tarefa 4 se mantém**; o rótulo fica em pendências. |
| Monaco sem rede | Abrir a tela de teste com a rede desligada (Wi-Fi e cabo) e registrar. |
| Redesenho ao redimensionar | Aumentar e diminuir a janela da tela de teste e registrar se sobra faixa velha. Se sobrar, investigar no `webview_flutter_windows` (`setSize`). *Decisão de quem escreveu:* corrigir só se couber no código do PyDEI (lado Dart da extensão); fork ou correção dentro do `webview_flutter_windows` fica fora desta tarefa e vai para pendências. |
| Memória do WebView2 | Medir a memória dos processos do Studio e do WebView2 com a tela de teste aberta, com um arquivo de 2 000 linhas. *Decisão de quem escreveu:* só medir e registrar; nenhum número reabre a decisão. |

### Guia `docs/operacao/monaco.md`

Em português, no menu "Operação" do `mkdocs.yml`. Conteúdo:
- **Onde a versão está fixada** (`monaco.json`) e como ver a versão instalada (`src/pydei/editor/monaco/VERSION`, ou `monaco.editor.VERSION` no console do WebView).
- **Como ver se há versão nova:** `https://registry.npmjs.org/monaco-editor/latest` e o CHANGELOG.
- **Checklist de compatibilidade antes de atualizar:**
  - o carregador AMD (`min/vs/loader.js`) ainda existe? O README da 0.58 avisa que o AMD está "deprecated" e será removido; se sumir, a página precisa migrar para o build ESM;
  - APIs usadas pela ponte (`addCommand`, `setModelMarkers`, `registerCompletionItemProvider` e as demais que as próximas tarefas usarem);
  - versão mínima do WebView2 Runtime;
  - licença e `ThirdPartyNotices`.
- **Como atualizar:**
  - trocar a versão e o hash em `monaco.json` (comando para obter o hash: `dist.integrity` do registro npm);
  - rodar o script;
  - fazer o roteiro de teste manual na tela de teste;
  - registrar a mudança.
- **Compatibilidade do lado Flutter:** o Flet fixa o Flutter (3.47.9 no Flet 1.1.4, com Dart 3.13.7). O `webview_flutter_windows` exige um Dart mínimo, e a armadilha do cache do `flet build` também vale aqui.

### Licenças

- O `pydei-editor` é MIT.
- O Monaco (MIT) e o `webview_flutter_windows` (BSD-3) vão junto com o Studio, não com os apps gerados.
- O `LICENSE` e o `ThirdPartyNotices.txt` do Monaco ficam dentro da pasta extraída.
- A distribuição com avisos de terceiros é assunto da 0.5; registrar em pendências.

## Restrições

- Flet 1.1.4, `flet build` com Flutter 3.47.9; Windows.
- `pydei.core` e `pydei.designer` continuam sem importar `flet`. O `pydei-editor` não precisa de 100% de cobertura (é interface), mas as funções puras de `client.py` e do script têm testes.
- `uv sync --locked`, `uv run pytest` e o CI continuam passando num clone sem cliente e sem Monaco.
- Textos da interface do Studio ficam em `pydei/studio/strings.py`. Os textos da tela de teste e do script podem ficar no próprio módulo, porque não são interface do Studio.

## Deixado para quem constrói

- Como fazer o `flet_desktop` usar o cliente (`flet.exe` via `FLET_VIEW_PATH`, ou outra forma que funcione), desde que não dependa da pasta atual.
- Os nomes internos de mensagens da ponte e a organização do `index.html`.
- Se o script usa `subprocess` com o `uv run flet build` ou chama o `flet-cli` de outra forma.
- O exemplo embutido da tela de teste.

## Resultados

Medidos em 2026-12-09, Windows 11, com o cliente compilado por `scripts/build_client.py` e a tela de teste.

| Item | Resultado |
|---|---|
| Build do cliente | Primeira vez (com download do Monaco): 333 s. Depois de mudar o Dart: 113 s. Sem mudanças: "client up to date" em 0,8 s. |
| Integridade | `integrity` com 1 caractere trocado: erro citando `0.58.0`, retorno 1, pasta do Monaco intacta e sem `VERSION` (conta como ausente). |
| Studio no cliente | `uv run pydei-studio examples/hello` abre em `build/studio-client/flet.exe`. Sem o cliente, abre no cliente padrão do Flet e imprime o aviso `CLIENT_MISSING`. |
| Tela de teste | Destaque de sintaxe, troca de tema, "Read back" (543 caracteres, sem CRLF), Tab do "Flet field" passando pelos dois botões e entrando no editor, Ctrl+S chegando ao Python ("ctrl+s received"). Arquivo que não é UTF-8 ou que não existe: mensagem de erro na tela. |
| Redesenho ao redimensionar | 900×600 → 1400×850 → 900×600: sem faixa com desenho antigo nas capturas. O problema da tarefa 4 não se repetiu. |
| Memória do WebView2 | Tela de teste com `sample_2000.py`: `flet.exe` 193 MB, `msedgewebview2.exe` 454 MB em 6 processos, `python.exe` 64 MB em 2 processos; total 711 MB (`WorkingSet64`). Registrado; não reabre a decisão. |
| Leitor de tela | Teste do dono com o Narrador na tela de teste (2026-12-09): o `TextField` do Flet é lido normalmente; ao mover pelo editor, o Narrador lê as linhas. Mas ao entrar no editor ele **não anuncia "Code editor"** e fala por muito tempo palavras de código. Causa provável: com `accessibilitySupport: 'on'`, o Monaco 0.58 sobe o `accessibilityPageSize` para 500 linhas, e o Narrador lê esse bloco ao receber o foco. Correção: `accessibilityPageSize: 10` e `role="application"` com `aria-label` no contêiner do editor. Aguardando novo teste do dono. |
| Monaco sem rede | Teste do dono com a rede desligada (2026-12-09): o editor abriu e funcionou normalmente. |

## Pronto quando

- `uv run python scripts/build_client.py` baixa o Monaco (com o hash conferido) e gera `build/studio-client/`. Rodado de novo sem mudanças, termina em segundos.
- `uv run pydei-studio examples/hello` abre no cliente compilado. Sem o cliente, abre no padrão e mostra o aviso.
- `uv run python -m pydei.editor.demo` mostra o Monaco funcionando com a rede desligada, com tema, leitura do texto, Tab para entrar no editor e o Ctrl+S chegando ao Python.
- As quatro pendências da tarefa 4 têm resultado registrado nesta spec.
- `docs/operacao/monaco.md` está no site, e `mkdocs build --strict` passa.
- `uv run pytest` e o ruff passam.
