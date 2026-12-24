# Pendências

Pendências conhecidas do PyDEI: ajustes adiados, limitações e decisões em aberto. Quando um item for resolvido, retire-o daqui e cite o commit na mensagem.

As decisões de produto que ainda dependem de validação ficam na seção 23.2 dos requisitos, não aqui.

## Versão 0.2

### Runtime

| Pendência | Detalhe | Quando |
|---|---|---|
| Apps sem várias janelas | O Flet não abre uma segunda janela a partir do Python. Um app PyDEI não consegue, hoje, abrir dois formulários em janelas separadas. O caminho do Studio (vários `ft.run_async` no mesmo processo) é candidato; a decisão está em aberto nos requisitos (§23.2). | Quando o runtime ganhar navegação entre formulários |

### Studio: janelas e Explorer (tarefa 5)

| Pendência | Detalhe | Quando |
|---|---|---|
| Posição e tamanho das janelas não são lembrados | A principal abre maximizada e o designer com o tamanho padrão, a cada sessão. | 0.4 |
| Explorer não vê mudanças feitas fora do Studio | A árvore é recarregada depois das operações do Studio e pelo botão Refresh. Vigiar o disco fica para depois; a tarefa 6 detecta mudanças no arquivo aberto. | 0.4 |
| Só o `.gitignore` da raiz é lido | Arquivos `.gitignore` em subpastas e as regras globais do Git são ignorados. | Quando fizer falta |
| Explorer sem menu no clique direito | O Flet 1.1.4 não abre um `PopupMenuButton` pelo código; as ações ficam no botão "⋯" de cada linha. | 0.4 |
| Arrastar arquivos no Explorer para mover | Fora do escopo da tarefa 5. | 0.4 |
| Dois clientes Flutter abertos | Cada janela é um processo `flet.exe`, com a memória correspondente. Medir na aceitação da 0.2. | 0.2, tarefa 15 |
| Designer aparece vazio durante a abertura | Enquanto a janela principal carrega o projeto (e mostra diálogos como "Create project?"), a janela do designer fica aberta e vazia. Escondê-la no começo não funcionou: o cliente Flet ignorou o `visible = True` depois, para uma janela escondida antes de aparecer pela primeira vez. Esconder e mostrar depois de aberta funciona. | 0.4 |
| Explorer relê o projeto inteiro a cada clique | `refresh()` chama `list_tree` em todo clique de pasta ou arquivo, inclusive nas pastas fechadas. Rápido em projetos pequenos; cachear a árvore ou listar só pastas abertas quando pesar. | Quando pesar |
| Apagar um form pela metade deixa o form aberto | Se o `send2trash` falhar depois do primeiro dos três arquivos, o form continua aberto no designer, e salvar recria os arquivos apagados. | 0.4 |
| Renomear formulários | Continua bloqueado no Explorer ("Renaming forms comes in 0.4"). Ver a pendência da 0.1. | 0.4 |

### Studio: diagnósticos (tarefa 10)

| Pendência | Detalhe | Quando |
|---|---|---|
| Problemas de arquivos fechados | A aba Problems só lista os arquivos abertos, porque o `pylsp` só analisa esses (opção C da spec, recusada). | Quando fizer falta |
| Regras do pyflakes | Não há como desligar ou configurar regras, nem mudar a severidade. | Quando fizer falta |
| Latência medida sem o Monaco | O teste automatizado mede do `change()` até o `publishDiagnostics` (p95 ≤ 1 s, cerca de 0,51 s hoje); a passagem ao Flet e o desenho do Monaco ficam fora. Na tela, o sublinhado apareceu antes do screenshot de 1,5 s, sem cronômetro. | Com testes de interface |
| Teste de latência lento | `test_diagnostics_latency` leva cerca de 30 s (20 edições com 1,2 s entre elas) e dobra o tempo da suíte. Marcar como lento se incomodar no CI. | Quando incomodar |
| Coluna errada em linhas com acento | Vem do `pylsp`: nos avisos do pyflakes a coluna inicial chega em bytes UTF-8 (em `s = "ação"; print(s, y)`, o `y` chega na coluna 23, e não 21), e nos erros de sintaxe ela chega deslocada em um caractere. A linha e a mensagem ficam certas; o sublinhado e a seleção do clique começam alguns caracteres à direita. Corrigir no cliente exige distinguir os dois casos; melhor resolver no `pylsp`. | Quando o `pylsp` corrigir, ou na 1.0 |
| Publicação atrasada depois da desistência | Um `publishDiagnostics` ainda no pipe de um servidor que caiu pode chegar depois da limpeza; sem novo servidor (desistência), esses problemas ficam até a próxima sincronização. Repassar notificações só da execução atual. | Quando incomodar |
| Limpeza e publicação intercaladas | `clear_diagnostics` limpa a lista e depois apaga as marcas aba por aba; uma publicação do servidor novo entre esses passos pode ficar sem marcas até a próxima edição. Improvável (o `pylsp` leva mais para subir). | Quando incomodar |
| Caminho a partir do uri | `uri_path` perde o servidor de caminhos UNC (`\\servidor\pasta`) e, no Python 3.12, troca a letra do drive para maiúscula. Hoje o projeto sempre passa por `resolve()`; usar o caminho da aba em vez de converter o uri. | Quando incomodar |
| Notificação durante o fechamento | `on_notification` não confere `studio.closing`; um diagnóstico publicado durante o fechamento só gera um traceback no stderr. | Quando incomodar |
| Aba Problems redesenhada inteira | Cada mudança reconstrói todas as linhas e atualiza o painel todo. Atualizar só a lista e limitar o número de linhas (por exemplo 500). | Quando houver muitos problemas |
| Teste de latência no CI | Mede cerca de 0,51 s contra o limite de 1 s; pode falhar num runner sobrecarregado. | Se falhar no CI |

### Studio: ir para definição (tarefa 12)

| Pendência | Detalhe | Quando |
|---|---|---|
| Propriedades dos componentes | F12 em `self.status.value` não acha nada: o Jedi não devolve a definição das propriedades declaradas só por anotação nos componentes do runtime. `self.status` funciona. | Com as docstrings do runtime |
| Avançar (Alt+→) | Só existe a volta. O histórico também não guarda saltos do Problems, da busca nem a troca de abas. | Quando fizer falta |
| Histórico sem acompanhar mudanças | As posições guardadas não seguem edições (voltam para a mesma linha, limitada ao fim do arquivo) nem renomeações (voltar a um arquivo renomeado mostra o erro de arquivo inexistente). | Quando incomodar |
| *Models* auxiliares não são descartados | Cada arquivo consultado fica na memória do Monaco até o Studio fechar. Descartar os antigos se pesar. | Quando pesar |

### Studio: autocomplete (tarefa 11)

| Pendência | Detalhe | Quando |
|---|---|---|
| Cancelar pedidos velhos | Pedidos que o Monaco abandonou continuam no `pylsp` até a resposta; mandar `$/cancelRequest`. | Quando pesar |
| Documentação vazia nos componentes | O `completionItem/resolve` devolve o tipo, mas os componentes PyDEI não têm docstring (runtime). | Com as docstrings do runtime |
| Sugestões em strings e comentários | `quickSuggestions` fica no padrão do Monaco: nada abre sozinho dentro de strings e comentários (o Ctrl+Espaço abre). | Quando fizer falta |
| Parâmetros de métodos | O `pylsp` insere `nome($0)` para um parâmetro posicional (sem o nome dele) e só monta snippets nos 25 primeiros itens (`resolve_at_most`); `asyncio.wait_for` entra sem parâmetros. | Quando incomodar |
| Referência a handler ganha parênteses | `botao.on_click = self.on_cl…` completa para `self.on_click()`. Aceitar, ou ligar `include_function_objects` (item duplicado sem parênteses). | Quando incomodar |
| Caminhos dentro de strings | Com snippets ligados, o `pylsp` escapa `\` e `/` nos itens de arquivo e pasta sem marcar `insertTextFormat: 2`; o Monaco insere `forms\\`. Tratar os tipos 17 e 19 como snippet no `index.html`. | Quando incomodar |
| Cancelamento no Monaco | As entradas de `waiting` no `index.html` só saem com a resposta; o token de cancelamento é ignorado. O Python sempre responde em até 5 s. | Quando incomodar |
| Servidor que caiu durante o sync | Com o reinício de 1 s pendente, `is_running()` é falso e o sync não para o servidor; o temporizador pode religá-lo no meio do sync. Usar `lsp.environment` sem olhar `is_running()`. | Quando incomodar |
| Corrida em `_give_up` | A conferência `run is self._run` e o `stop()` não ficam sob a mesma trava; um `start()` concorrente nesse intervalo seria parado. Janela mínima. | Quando incomodar |
| Clique em Problems sem destaque | A linha da lista não muda de cor ao passar o mouse e não é alcançável pelo teclado. | 1.0 (acessibilidade) |

### Studio: language server (tarefa 9)

| Pendência | Detalhe | Quando |
|---|---|---|
| Jedi executa o Python do projeto | Com `jedi.environment` apontando para o `.venv`, o Jedi roda o Python do projeto para descobrir o `sys.path`, e isso executa os `.pth` do projeto. O modo restrito precisa desligar essa configuração ou o servidor. Os plugins do `pylsp` vêm só do ambiente do Studio. | 0.4 (modo restrito) |
| `pylsp` num Studio empacotado | O cliente abre `sys.executable -m pylsp`, que supõe um Python comum. O instalador precisa de outra forma de abrir o servidor. | 0.5 |
| Arquivos alterados fora das abas | Sem `workspace/didChangeWatchedFiles`: o Jedi lê esses arquivos do disco quando precisa. | Quando incomodar |
| `black` instalado sem uso | O `pylsp` 1.15 exige o `black` como dependência, mesmo sem o plugin de formatação. | Quando o `pylsp` deixar de exigir |
| Erros do `pylsp` sem log | O stderr do servidor só aparece no console quando o Studio desiste de reiniciar (últimas 50 linhas). Não há arquivo de log. | Quando incomodar |
| `pylsp` parado antes do sync | Quando o Jedi passar a abrir o Python do `.venv` (pedidos das tarefas 10 a 12), esse subprocesso pode prender arquivos `.pyd` e fazer o `uv sync` ou o "recriar ambiente" falharem no Windows. Parar o servidor antes do sync, como já se faz com o app. | 0.2, tarefa 10 |
| Prazos e pedidos do servidor | `request()` não tem prazo; um `initialize` que responde erro deixa o servidor sem ficar pronto e sem aviso; pedidos do servidor (`client/registerCapability`, `window/workDoneProgress/create`) chegam ao `on_notification` como se fossem notificações. Tratar nas tarefas 10 a 12. | 0.2, tarefas 10 a 12 |
| Corridas raras no ciclo de vida | Fechar o Studio enquanto um `start()` ainda para o servidor antigo pode abrir um `pylsp` novo, que morre quando o Studio termina. Os pedidos pendentes são compartilhados entre execuções, então uma queda tratada depois de um novo `start()` pode falhar um pedido da execução nova. | Quando incomodar |
| `pylsp` fora do Windows | O `Popen` do servidor não usa `start_new_session`, então o `kill_tree` (`killpg`) do Linux e do macOS falharia. | Etapa Linux |
| Inserção do designer não vista na tela | A inserção de um evento numa aba aberta foi verificada com um roteiro sobre o cliente real (o texto montado a partir dos eventos bateu com o do Monaco), não pelo designer na tela. | 0.2, tarefa 15 |

### Studio: identidade visual (tarefa 8.1)

| Pendência | Detalhe | Quando |
|---|---|---|
| Tema de alto contraste | Só há Dark, Light e System; o alto contraste do Windows não é seguido. | 1.0 |
| Ícones por tipo de arquivo | O Explorer usa os ícones genéricos do Material para pastas e arquivos. | 0.3 |
| Ícones na paleta | Os componentes da paleta são só texto. | 0.3 |
| Ícone do `.exe` do cliente | O `build_client.py` copia a logo para `client/src/assets/icon.png`, mas o `flet.exe` só muda depois de recompilar o cliente; não foi conferido. A janela já usa a logo (`page.window.icon`). | 0.2, tarefa 15 |
| Nome da empresa do cliente | A escolha de tema fica em `%APPDATA%\Your Company\pydei-studio-client`, o nome padrão do `flet build`. Definir `company` no `pyproject.toml.in` do cliente (isso muda a pasta, e a escolha salva se perde uma vez). | 0.2, tarefa 15 |
| Tema "System" não acompanha a troca do Windows com o Studio aberto | Ninguém trata `page.on_platform_brightness_change`: a janela muda, mas o Monaco e a logo do menu ficam no tema anterior até trocar o tema pelo menu. | 0.3 |
| Cores do Monaco duplicadas | `index.html` repete as cores do `theme.py` sem teste que as amarre. | 0.3 |
| Seleção na área de design usa o azul padrão do Material | `PRIMARY` é resolvido dentro do tema padrão do formulário, não no azul do Studio. Só cosmético. | Quando fizer falta |
| Ponto dourado na barra de status | O ponto de "Running" sobre o azul tem contraste abaixo de 3:1; o texto ao lado carrega o significado. | Quando fizer falta |
| Teste do pacote precisa do backend de build | `test_assets_are_packaged` roda `uv build`; sem o hatchling em cache, precisa de rede. | Quando fizer falta |
| Run desabilitado não conferido na tela | O estilo do Run muda com o estado (dourado habilitado, cinza desabilitado), mas a preparação do ambiente terminou rápido demais para capturar. | 0.3 |

### Studio: designer e editor (tarefa 8)

| Pendência | Detalhe | Quando |
|---|---|---|
| Renomear o método junto com o componente | Renomear um componente ou trocar o nome do handler não renomeia o método no `.py`; o form passa a apontar para o nome novo e o método antigo fica. | 0.4 |
| Métodos órfãos | Não há como desvincular um evento pelo Inspector, e um método sem evento continua no `.py`. | 0.4 |
| Atraso do clique simples | Com `on_double_tap` no mesmo `GestureDetector`, o Flutter espera o tempo do duplo clique antes de entregar o clique simples, então selecionar um componente ficou um pouco mais lento. | 0.3 |
| Método inexistente no Inspector | O Inspector não avisa quando o evento aponta para um método que não existe no código. | 0.4 |
| Seleção errada com quebras de linha raras | Depois de criar o método, o `pass` é achado com `str.splitlines()`, que também quebra em `\x0c`, `\x1c`, `\x85` e `\u2028`; um desses acima do método desloca a seleção uma linha. Trocar por `split("\n")`. | 0.3 |
| Duplo clique antes da janela principal ficar pronta | Não faz nada e não avisa. | 0.3 |

### Studio: busca (tarefa 7)

| Pendência | Detalhe | Quando |
|---|---|---|
| Substituir em vários arquivos | Só a busca no projeto entrou na 0.2; substituir continua dentro do arquivo (Ctrl+H). | 0.4 |
| Filtros de inclusão e exclusão | Sem `*.py` ou `!tests/` no painel de busca. | 0.4 |
| Busca lê o disco | Abas com alterações não salvas aparecem com o texto salvo, e a seleção do achado pode cair no lugar errado nessa aba. | 0.4 |
| Resultados não se atualizam sozinhos | Depois de editar ou salvar, é preciso buscar de novo. | 0.4 |
| Regex catastrófica prende a thread | Um padrão como `(a+)+$` numa linha longa pode demorar muito; o cancelamento só age entre arquivos. A janela não trava, mas a thread continua até terminar o arquivo. | Quando fizer falta |
| Enter busca duas vezes | Digitar e apertar Enter em menos de 300 ms roda a busca e a repete depois da pausa; grupos recolhidos voltam a abrir. | 0.4 |
| `\r` sozinho conta linha diferente | Python separa linhas só no `\n` e o Monaco também no `\r` sozinho; num arquivo assim, o achado é selecionado na linha errada. | Quando fizer falta |
| Lista grande de resultados não medida | 2000 resultados viram milhares de controles numa atualização; pode pesar. Medir; se pesar, achatar a lista ou limitar as linhas por arquivo. | 0.2, tarefa 15 |
| Erro inesperado na busca some | Uma exceção fora de `OSError`/`TextFileError` numa busca disparada pela digitação só vai para o log do asyncio; o painel não mostra nada. | 0.4 |
| Negrito do achado procurado de novo no trecho | Com lookbehind ou âncoras, o negrito pode marcar outra ocorrência da mesma linha; o clique seleciona a certa. | Sem prazo |

### Studio: editor com abas (tarefa 6)

| Pendência | Detalhe | Quando |
|---|---|---|
| Quebras de linha misturadas viram uma só | Um arquivo com LF e CRLF misturados é salvo todo em CRLF depois de editado. Arquivo salvo sem edição não é regravado. | Quando fizer falta |
| `uri` interno do Monaco não muda ao renomear | Renomear troca a chave do documento na ponte, mas o *model* continua com o `uri` antigo. O language server (tarefa 9) precisa do caminho novo. | 0.2, tarefa 9 |
| Só UTF-8 e até 1 MB | Arquivos maiores ou em outra codificação não abrem (mensagem de erro). | Quando fizer falta |
| Abas não são lembradas entre sessões | O Studio abre sem abas. | 0.4 |
| Apagar no Explorer descarta edições da aba sem avisar | A confirmação de apagar só avisa das alterações do form; a aba do arquivo apagado fecha mesmo com alterações. | 0.4 |
| Aba fica "(deleted)" quando o arquivo volta com a mesma data | Restaurar da Lixeira mantém o `mtime`; a assinatura bate e a marca não sai. | 0.4 |
| `get_text` sem resposta | Se a ponte devolver `null` (documento desconhecido) ou estourar o tempo, salvar levanta uma exceção em vez de mostrar uma mensagem. | 0.4 |
| Prévia substituída antes do evento de alteração | Digitar na aba de prévia e abrir outro arquivo em poucos milissegundos, antes de o `change` chegar, descarta o que foi digitado. | 0.4 |
| Tema do editor lido uma vez | Com o tema do sistema, trocar o tema do Windows com o Studio aberto não muda o Monaco. | Com o seletor de tema |
| Mensagem "cannot display" sem uso | O Studio mostra o texto do `TextFileError` ("x is larger than 1 MB"); `TEXT["cannot_display"]` ficou sem uso. | 0.4 |
| Clique na aba espera o duplo clique | O `GestureDetector` com `on_double_tap` atrasa o `on_tap` em cerca de 300 ms. | 0.4 |
| "Reload" no aviso de salvar conta como salvo | Se o Reload falhar, o Run continua. O usuário já escolheu descartar as edições. | Sem prazo |

## Versão 0.1 (protótipo)

Itens encontrados durante a implementação e a aceitação da versão 0.1 (relatório em `desenvolvimento/aceitacao-0.1.md`).

### Studio: interface

| Pendência | Detalhe | Quando |
|---|---|---|
| Componente com `expand` não preenche o espaço na área de design | O `expand` é aplicado ao `Draggable` que envolve o componente, e o Flet o ignora. Uma saída possível é envolver o componente em um `ft.Container(expand=...)`. No app em execução, o `expand` funciona. | 0.4 |
| Painéis da coluna esquerda com larguras diferentes | A paleta e a árvore de componentes ficam com larguras diferentes. Uma saída possível é usar `horizontal_alignment=STRETCH` na coluna. | 0.4 |
| Inspector perde o foco depois de cada edição | O Inspector é reconstruído a cada mudança no estado. Depois de aplicar um valor, o usuário precisa clicar de novo no próximo campo. | 0.4 |
| Studio nem sempre abre maximizado | O `page.window.maximized = True` às vezes não tem efeito na primeira abertura. | 0.4 |
| Paleta sem rolagem | Uma coluna com rolagem em volta dos `Draggable` impedia o arrasto de começar, então a paleta ficou sem rolagem. Ela vai transbordar quando houver mais componentes. | 0.4 |
| Formulário não pode ser renomeado pelo Studio | O nome do formulário é o nome do arquivo, e o campo fica desabilitado no Inspector. Renomear exige renomear os três arquivos e a classe do usuário. | 0.4 |

### Studio: eventos e execução

| Pendência | Detalhe | Quando |
|---|---|---|
| Stop encerra o app sem fechamento gracioso | O Stop encerra a árvore de processos (`taskkill /T /F`). O app não recebe nenhum aviso para terminar o que estava fazendo. | 0.3 |

### Runtime

| Pendência | Detalhe | Quando |
|---|---|---|
| Erros de layout do Flutter não aparecem em lugar nenhum | No modo release, um erro de layout vira uma caixa cinza, sem mensagem no terminal. Foi assim que o bug do `expand=False` na `Row` com `wrap` passou despercebido até a aceitação. Falta um modo de depuração ou registro desses erros. | 0.3 |

### Projetos gerados

| Pendência | Detalhe | Quando |
|---|---|---|
| `main.py` gerado não passa no ruff do repositório | A regra de imports do repositório trata `pydei` como pacote próprio. Por isso `examples/` ficou fora do ruff. | 0.2 |

### Qualidade e infraestrutura

| Pendência | Detalhe | Quando |
|---|---|---|
| Trechos de código dos documentos fora do ruff | `docs/` está excluído do ruff, porque o ruff 0.17 formata blocos de código em Markdown. | Sem prazo |

### Documentação

| Pendência | Detalhe | Quando |
|---|---|---|
| Assinatura de `create_form` desatualizada na especificação | A seção 6.4 diz `create_form(project, folder, name)`, mas a implementação segue o plano: `create_form(folder, name)`. | Próxima revisão da especificação |
| Guia do usuário em inglês | Previsto nos requisitos a partir da 0.2. | 0.2 |

### Idioma do Studio

| Pendência | Detalhe | Quando |
|---|---|---|
| Traduções do Studio | O formato está decidido (seção 21.6 dos requisitos): `pydei/studio/locales/<idioma>.json`, com as chaves de `strings.py` e o inglês como padrão. Faltam o carregamento, a escolha do idioma (que depende de uma tela de configurações), o teste das chaves e dos campos, e a primeira tradução (pt-BR). | Pós-1.0 |

## Versão 0.2

### Integração contínua

| Pendência | Detalhe | Quando |
|---|---|---|
| Testes de interface com `flet test` | O CI não testa a interface. Os testes de integração do Flet exigem o Flutter SDK e um build do app, e não está provado que a janela abre no runner Windows do GitHub. | 0.2, tarefa 6 |
| CI no Linux | O CI roda só em `windows-latest`. O core e o designer não dependem do Windows. | Com o suporte a Linux |
| Workflow sem `permissions:` explícito | O `GITHUB_TOKEN` usa o escopo padrão do repositório. O CI só precisa de leitura (`permissions: contents: read`). | Sem prazo |
| `uv run` do job `docs` sem `--locked` | Hoje é seguro, porque o `uv sync --locked` vem antes. Um `env: UV_LOCKED: 1` no workflow garantiria o mesmo em todos os passos. | Sem prazo |

### Ambiente do projeto

| Pendência | Detalhe | Quando |
|---|---|---|
| Projeto preso ao caminho do workspace | O `[tool.uv.sources]` aponta para o `pydei-runtime` do workspace do Studio (editável). O projeto só roda em máquinas com o workspace nesse caminho; o Studio corrige o caminho ao abrir. | Publicação no PyPI (0.5) |
| Studio instalado fora do workspace não prepara ambientes | Sem o workspace, não há runtime para apontar; o Studio mostra `runtime_not_found` e desabilita o Run. | Publicação no PyPI (0.5) |
| `[tool.pydei] python` vazio ou começando com `-` | `""` é ignorado sem aviso, e `-x` vira argumento do uv. O arquivo é do próprio usuário. | Sem prazo |
| `test_sync_creates_working_venv` falha na suíte completa | Passa sozinho, mas falha quando roda com os outros testes: o `uv sync` recebe `VIRTUAL_ENV=C:\PyDEI\.venv` e diz que o `.venv` temporário "não é um ambiente Python válido". Provável vazamento de estado entre testes ou do `VIRTUAL_ENV` herdado. Visto em 2026-12-08, sem mudança de código no branch. | 0.2 |
| `flet[desktop]` como dependência do runtime | Necessário para `python src/main.py` (RF-021). Conferir na estratégia de empacotamento se o `flet build`/`flet pack` precisa remover o `flet-desktop` do app gerado. | 0.5 |

### Execução e console

| Pendência | Detalhe | Quando |
|---|---|---|
| Painel inferior sem redimensionar | A altura do painel aberto é fixa (200 px). Falta arrastar a borda. | 0.4 |
| Copiar o console inteiro | A seleção (`SelectionArea`) só alcança as linhas já desenhadas, porque a lista é montada sob demanda. Falta um botão "Copy all". | 0.4 |
| Clicar num traceback não abre o arquivo | Depende do editor. | 0.2, tarefa 8 |
| Teste de tempo de abertura fora do CI | `test_startup_time.py` (RNF-006) é pulado no CI e quando `examples/hello/.venv` não existe. Medido em 1,97 s na máquina de desenvolvimento. | Com testes de interface no CI |
| Restart demora quando o app trava a saída | Se o app não fecha os pipes em 2 s depois do Stop, as linhas atrasadas da execução antiga são descartadas. | Sem prazo |
| Stop e Run param a interface por um instante | O `runner.stop()` roda no loop do Flet (`taskkill`, espera e `join` de até 2 s). Usar `asyncio.to_thread`. | Sem prazo |
| Saída atrasada depois do separador | Se o `join` de 2 s estourar, linhas da execução antiga podem aparecer depois do separador da nova, porque o contador de execução só muda no `start()`. | Sem prazo |
| Clear fora do loop do Flet | O handler síncrono do Clear roda numa thread enquanto o `flush_loop` mexe na lista; no pior caso, uma linha se perde. | Sem prazo |
| Falha ao iniciar o app sem tratamento | Se o `Popen` falhar (interpretador do `.venv` sumiu depois do sync), o erro não vai para o console. | Sem prazo |
| Stop junto com a saída natural do app | O console mostra "Process stopped" em vez do código de saída. | Sem prazo |

### Validação técnica do editor

| Pendência | Detalhe | Quando |
|---|---|---|
| Rótulo do editor no leitor de tela | Ao entrar no editor, o Narrador diz "inserir, inglês, ..." e não anuncia "Code editor", apesar do `ariaLabel` do Monaco e do `aria-label` no contêiner. A leitura das linhas funciona. Investigar o nome acessível do `textarea` do Monaco no WebView2 em textura e se o `lang="en"` da página causa o anúncio do idioma. | 0.2, tarefa 6 |
| WebView no Linux e no macOS | O `webview_flutter_windows` só existe para Windows. A etapa Linux precisa de outro WebView para Flutter, ou do plano B (`code_forge`). | Etapa Linux |
| Avisos de terceiros do editor na distribuição | O Monaco (MIT, com `ThirdPartyNotices.txt`) e o `webview_flutter_windows` (BSD-3) vão junto com o Studio. O instalador precisa levar as licenças e os avisos. | 0.5 |
| Cliente do Studio baixado de uma release | Hoje quem desenvolve compila o cliente com `scripts/build_client.py` (cerca de 5 min na primeira vez). Publicar o cliente compilado numa release e baixá-lo. | 0.5 |
| Monaco obsoleto no build AMD | A página usa `min/vs/loader.js`, que o Monaco marcou como obsoleto. Migrar para o build ESM quando o AMD sumir (ver `docs/operacao/monaco.md`). | Quando o Monaco remover o AMD |
| Aviso de `build/windows` na pasta atual | O Studio só avisa (stderr) quando a pasta atual tem `build/windows/*.exe`, e o aviso não aparece quando o cliente ou o Monaco faltam. Avaliar `os.chdir` antes do `ft.run` ou checar isso primeiro. | 0.2, tarefa 6 |
| Workers do Monaco em outra origem | A página fica em `https://pydei.editor` e o Monaco em `https://pydei.monaco`; os workers do Monaco (módulos) talvez não carreguem e rodem na thread da interface. Conferir no console do WebView; se falhar, servir tudo de um host só. | 0.2, tarefa 6 |
| Erros de rede e de tar no script do cliente | `IncompleteRead` e `tarfile.TarError` saem como traceback em vez de `error: ...` (sem estrago: a pasta não é tocada). | Quando incomodar |
| Compilar com o Studio aberto | Com `flet.exe` em uso, a cópia para `build/studio-client` falha no meio. Copiar para uma pasta temporária e trocar, ou avisar para fechar o Studio. | Quando incomodar |
| Versão do `flet-cli` fora da impressão | Mudar as versões fixadas em `scripts/build_client.py` não força recompilar; usar `--force`. | Ao atualizar o Flet |
| Caminhos do `pydei-editor` só valem no workspace | `WEB_DIR` e `MONACO_DIR` partem da pasta do pacote no repositório; num wheel instalado não existem. | 0.5 (distribuição) |
| `value` do `CodeEditor` é só o texto inicial | `set_value` não atualiza `value`, e as edições não voltam para a propriedade; se o widget for recriado, volta ao texto inicial. Definir na tarefa 6 (abas). | 0.2, tarefa 6 |
| Atraso visível da tecla no Monaco | A medição (p95 de 4,4 ms) é interna ao JavaScript e não inclui a cópia da textura para o quadro do Flutter. | 0.2, tarefa 6 |
| Testes de interface automatizados precisam de DPI e scan code | Um roteiro de teste precisa chamar `SetProcessDPIAware` e mandar o scan code das teclas, senão cliques e Ctrl não chegam ao Flutter. Teclas dentro do WebView vão para o Monaco, não para o Flutter. | Com testes de interface |
