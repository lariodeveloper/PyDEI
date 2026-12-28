# Pendências

Pendências conhecidas do PyDEI: ajustes adiados, limitações e decisões em aberto. Quando um item for resolvido, retire-o daqui e cite o commit na mensagem.

As decisões de produto que ainda dependem de validação ficam na seção 23.2 dos requisitos, não aqui.

## Versão 0.3

### Studio: breakpoints (tarefa 3)

| Pendência | Detalhe | Quando |
|---|---|---|
| Apagar a linha marcada passa a marca para a seguinte | É o comportamento do Monaco, igual ao do VS Code. O Ctrl+Z devolve a marca ao lugar. | Só se incomodar |

### Debugger (tarefas 1, 2, 4 e 5)

| Pendência | Detalhe | Quando |
|---|---|---|
| App congelado se o Studio cair durante uma pausa | Sem o pedido `disconnect`, o app continua parado e precisa ser encerrado pelo Gerenciador de Tarefas. Fechar o Studio normalmente encerra o app. Resolver a queda exige código específico do Windows (por exemplo, um Job Object), e o caso é raro. | Sem versão definida |
| Hover avalia no nível escolhido da pilha | O mesmo nome em outra função mostra o valor do nível atual, e também aparece em comentários e textos. Como no VS Code. | Só se incomodar |
| Pause com o app ocioso para no `run(...)` | Sem código do usuário rodando, o Pause espera algo acontecer na janela e para na única linha do usuário na pilha, o `run(MainWindow)` do `main.py`, e não no método do evento. Vem do debugpy. O guia explica e indica o breakpoint. | Só se incomodar |
| Debugger com o Python embutido não verificado | A validação usou o Python do workspace. Falta conferir com o Studio instalado. | 0.5 |
| Licença do `pydevd` na distribuição | O instalador do Studio precisa levar o texto da EPL-1.0 e dizer onde está o código-fonte (requisitos §2.6). | 0.5 |
| Processos Python filhos não são depurados | Um app que abre outro processo Python roda normalmente na depuração, mas os breakpoints só valem no processo principal (`subProcess` desligado). | Sem versão definida |

## Versão 0.2

### Runtime

| Pendência | Detalhe | Quando |
|---|---|---|
| Apps sem várias janelas | O Flet não abre uma segunda janela a partir do Python. Um app PyDEI não consegue, hoje, abrir dois formulários em janelas separadas. O caminho do Studio (vários `ft.run_async` no mesmo processo) é candidato; a decisão está em aberto nos requisitos (§23.2). | Quando o runtime ganhar navegação entre formulários |

### Studio: janelas e Explorer (tarefa 5)

| Pendência | Detalhe | Quando |
|---|---|---|
| Atualização do Studio | A área de novidades da tela inicial é o lugar para avisar de uma versão nova, baixar e instalar. Depende do instalador. | Depois do instalador (0.5) |
| Sem autocompletar no modo restrito | O language server começa na pasta do projeto e o Jedi roda o Python dele, então fica desligado. Um servidor em outra pasta, só com o Python do Studio, daria o autocompletar básico. | Quando fizer falta |
| Só o `.gitignore` da raiz é lido | Arquivos `.gitignore` em subpastas e as regras globais do Git são ignorados. | Quando fizer falta |
| Memória acima da meta | O Studio com um projeto e uma aba usa cerca de 1,1 GB (dois `flet.exe`, WebView2, Python e pylsp), contra a meta de 500 MB do RNF-007. Medida em `desenvolvimento/aceitacao-0.2.md`. Rever a meta ou reduzir o uso. | 1.0 |
| Explorer relê o projeto inteiro a cada clique | `refresh()` chama `list_tree` em todo clique de pasta ou arquivo, inclusive nas pastas fechadas. Rápido em projetos pequenos; cachear a árvore ou listar só pastas abertas quando pesar. | Quando pesar |
| Mover, ou renomear uma pasta, não atualiza os imports | Só renomear um formulário muda os arquivos que o usam. As configurações de execução que apontam para o arquivo movido também não mudam. | Quando incomodar |
| Mover arquivos só com o mouse | Falta um "Move to…" no menu do Explorer para quem usa o teclado. | Quando fizer falta |
| Mudanças de fora só aparecem ao voltar ao Studio | O Explorer relê a pasta quando a janela ganha foco e quando o app termina; com o Studio visível ao lado de outro programa, é preciso clicar nele ou em Refresh. | Quando incomodar |
| Nome do formulário em textos | Renomear não muda nem lista usos como `importlib.import_module("forms.main_window")`, nem os que estão em comentários e anotações entre aspas. | Quando incomodar |

### Studio: diagnósticos (tarefa 10)

| Pendência | Detalhe | Quando |
|---|---|---|
| Problemas de arquivos fechados | A aba Problems só lista os arquivos abertos, porque o `pylsp` só analisa esses (opção C da spec, recusada). | Quando fizer falta |
| Regras do pyflakes | Não há como desligar ou configurar regras, nem mudar a severidade. | Quando fizer falta |
| Latência medida sem o Monaco | O teste automatizado mede do `change()` até o `publishDiagnostics` (p95 ≤ 1 s, cerca de 0,51 s hoje); a passagem ao Flet e o desenho do Monaco ficam fora. Na tela, o sublinhado apareceu antes do screenshot de 1,5 s, sem cronômetro. | Com testes de interface |
| Teste de latência lento | `test_diagnostics_latency` leva cerca de 30 s (20 edições com 1,2 s entre elas) e dobra o tempo da suíte. Marcar como lento se incomodar no CI. | Quando incomodar |
| Coluna errada em linhas com acento | Vem do `pylsp`: nos avisos do pyflakes a coluna inicial chega em bytes UTF-8 (em `s = "ação"; print(s, y)`, o `y` chega na coluna 23, e não 21), e nos erros de sintaxe ela chega deslocada em um caractere. A linha e a mensagem ficam certas; o sublinhado e a seleção do clique começam alguns caracteres à direita. Corrigir no cliente exige distinguir os dois casos; melhor resolver no `pylsp`. | Quando o `pylsp` corrigir, ou na 1.0 |
| Teste de latência no CI | Mede cerca de 0,51 s contra o limite de 1 s; pode falhar num runner sobrecarregado. | Se falhar no CI |
| Janelas do Studio sumiram num teste manual | Uma vez (2026-12-25), com o Studio dirigido por um script, as três janelas sumiram logo depois de uma captura de tela, com alterações por salvar. O Windows não registrou queda, a causa não foi encontrada e os mesmos passos não repetiram o caso. | Se acontecer de novo |
| Janela do designer oculta na abertura | Uma vez (2026-12-25), com o Studio dirigido por um script, a janela do designer ficou oculta pouco depois de abrir, sem ninguém fechá-la. O estado é o mesmo de um clique no X ou de outro programa escondendo a janela. Em 18 aberturas, até quatro ao mesmo tempo e três com 55 s, não se repetiu. **View > Designer** traz a janela de volta, sem perder nada. Se repetir, registrar os eventos da janela e a posição do mouse. | Se acontecer de novo |
| Teste do debugger instável | `test_debug_run_waits_for_the_debugger` falhou uma vez no 3.12, com três suítes ao mesmo tempo (2026-12-25), e passou nas repetições. Suspeita: o teste confere a porta conectando e desconectando, e o debugpy pode tratar isso como o fim do cliente. | Se falhar no CI |

### Studio: redesenho da interface

Partes da proposta de 24/12/2026 (imagens em `desenvolvimento/propostas/2026-12-24-redesign/`) que ficaram para depois da 0.2.

| Pendência | Detalhe | Quando |
|---|---|---|
| Valores locais sem criptografia | O valor das variáveis locais de uma configuração de execução fica em texto puro nas preferências do Studio (`run_env`). O Gerenciador de Credenciais do Windows seria o lugar para senhas. | Quando incomodar |
| Propriedades que o Delphi tem e o PyDEI não | Borda no botão, maiúsculas no TextField (`CharCase`), cursor do mouse, ordem do Tab, herança de fonte e cor do container e referência a outro componente (`FocusControl`). | Quando fizer falta |
| `width` numa Column com `stretch` | O Flutter dá ao filho a largura inteira e ignora `width` e `max_width`. O guia avisa. | Quando incomodar |
| JSON Schema das propriedades | O schema publicado descreve `props` como um objeto aberto; tipos e valores são conferidos só pelo `validate`. | Quando alguém usar o schema fora do Studio |
| Rótulo acessível num leitor de tela | O `semantics_label` foi conferido no depurador de semântica do Flutter, não no Narrador. | 1.0 (acessibilidade) |
| Designer num leitor de tela | Os rótulos foram conferidos na árvore de acessibilidade do Windows (UI Automation), sem ouvir o Narrador nem o NVDA. Falta ouvir o anúncio da seleção ao andar pela árvore. | 1.0 (acessibilidade) |
| Seletor de cor completo | O diálogo tem as cores do tema e uma paleta de 72 cores fixas; outra cor precisa ser digitada. Faltam matiz e saturação. | Quando incomodar |
| Ação única para um comando | No Delphi, o `TActionList` guarda o texto, o ícone, o atalho e o método num lugar só, e o menu, a barra e o botão apontam para ele. No PyDEI cada um aponta para o mesmo método; desabilitar o comando exige desabilitar cada um. Dá para acrescentar sem quebrar projetos. | Quando fizer falta |
| Abrir o menu do aplicativo com Alt ou F10 | O Flet não dá foco a um menu pelo código, e o Tab pula a barra. Os atalhos dos itens funcionam. | 1.0 (acessibilidade) |
| Itens do menu na área de design | A área mostra só os nomes dos menus da barra. Os itens ficam na árvore, e o menu aberto aparece no Preview. | Quando incomodar |
| Salvar arquivo no Linux e no macOS | `save_file` usa a janela do Windows (`GetSaveFileNameW`), porque a do Flet esvazia o arquivo que a pessoa aceita substituir. As outras três funções usam o Flet. | Etapa Linux |
| Campo de arquivo pronto e arrastar arquivos | Um campo com o caminho e o botão "…", e soltar arquivos do Windows no aplicativo. Hoje o campo se monta com um TextField e um Button. | Quando fizer falta |
| Mais do gráfico | Cor de cada série, barras empilhadas, evento de clique numa barra ou fatia, salvar como imagem e uma escala que não comece no zero. | Quando fizer falta |
| Painel lateral Database | Uma lista com os models do projeto, que os cria na pasta certa e os abre com um clique. Pedido pelo dono em 2026-12-27, para desenhar com calma. O menu Database (tarefa 28b) já cria e migra. | A definir |
| Terminal dentro do Studio | Usar um terminal fora do Studio incomodou o dono. Um de verdade precisa de um componente novo no cliente (por exemplo, `xterm` com o ConPTY do Windows). O menu Database e o Run Tests dispensam o terminal nos casos comuns. | A definir |
| Outras teclas no Explorer | Só F2 funciona. Faltam as setas, Enter para abrir e Delete para apagar. | Quando incomodar |
| Aba Favorites no Inspector | As propriedades mais usadas numa aba, como no Lazarus. A busca de propriedades entrou no lugar. | Se a busca não bastar |
| Fontes no pacote do app | `font_family` só usa fontes instaladas; não há como levar uma fonte junto com o app. | 0.5 (empacotamento) |
| Configuração do projeto: ícone fora do Windows | O runtime usa `icon.ico`, que só tem efeito no Windows, e o `flet build` ignora um `.ico` no Linux e no macOS. Lá será preciso um `icon.png`. | Com o Linux |
| Configuração do projeto: README | O `README.md` do projeto padrão lista as bibliotecas do começo e não acompanha o que se marca depois. | Quando incomodar |
| Select: valores no designer | No Inspector, as opções são só textos. Um código fixo com nome, como `P` para Pendente, precisa do código do aplicativo. | Quando incomodar |
| Select com `search`: escrever direto no campo | As letras digitadas com o foco no campo não abrem a busca; é preciso abri-la antes. | Quando incomodar |
| Select com `search`: mais colunas | A janela mostra só o nome, sem o CNPJ ou a cidade ao lado. | Quando fizer falta |
| Máscara: dígito verificador | A máscara confere o formato do CPF e do CNPJ, não o número. Um validador pronto em `services/` ajudaria. | Quando incomodar |
| Máscara: texto trocado por inteiro | Ao selecionar tudo e colar outro número, a pontuação só aparece ao sair do campo. | Quando incomodar |
| NumberField: ponto do teclado numérico | Num Windows com vírgula decimal, um teclado americano manda ponto na tecla decimal, e `12.50` fica vermelho. O Delphi e o Excel trocam a tecla pelo separador do Windows. | Quando incomodar |
| NumberField: colar com a moeda | Colar `R$ 1.234,56` não faz nada: o filtro do Flet recusa o texto inteiro se uma letra não serve. | Quando incomodar |
| NumberField: grupos de dígitos | Os milhares são sempre de três em três; na Índia não são. | Quando alguém pedir |
| DatePicker: hora | O componente só tem a data. Falta um campo de hora, ou de data e hora. | Quando incomodar |
| DatePicker e NumberField fora do Windows | O formato e o idioma vêm do registro do Windows. Nos outros sistemas, a data aparece como `2026-12-31`, o número como `1,234.50` e o calendário, em inglês. | Com o Linux |
| DatePicker num leitor de tela | O Flutter junta o botão do calendário com o campo na árvore de acessibilidade. Conferir se o Narrador anuncia o botão. | 1.0 (acessibilidade) |
| DatePicker, NumberField e máscara: erro enquanto se digita | O texto de erro só some no Enter ou ao sair do campo, não durante a correção. | Quando incomodar |
| Teste que falhou uma vez | Em 2026-12-27, um teste do Studio ou do runtime falhou numa execução com outras duas suítes em paralelo e não falhou nas seis seguintes. O nome se perdeu. Suspeita: um dos que medem tempo. | Se voltar, anotar o nome |
| Leitura de extrato OFX | Fora do projeto padrão: o `ofxtools` é GPL-3.0 e o `ofxparse` não publica wheel. | Quando houver uma biblioteca adequada |
| Migrations no app empacotado | O `upgrade()` lê os arquivos de `src/db/migrations/`. Conferir no `flet build`, que pode compilar os `.py`, e se o pytest fica de fora. | 0.5 (empacotamento) |
| Abertura do projeto padrão | Importar o SQLAlchemy e o Alembic soma cerca de 0,55 s à abertura do app, com ou sem o PyDEI. | Quando incomodar |
| Componentes novos na biblioteca | Switch, Slider, Panel e DataGrid ficam fora da 1.0 (decidido em 2026-12-26). O Radio passou para a 0.4 em 2026-12-27. | Depois da 1.0 |
| Grid: largura por tamanho de janela | Cada filho ocupa um número fixo de colunas. O Flet aceita um número por largura (`xs`, `md`), para reorganizar a grade numa janela estreita. | Depois da 1.0, ou se fizer falta |
| TabView: abas pelo código | O código do usuário não cria, esconde nem reordena abas com o app aberto, e uma aba não tem ícone. | Quando fizer falta |
| Tab: largura da página | A página tem a largura do conteúdo, como uma Column dentro de outra, então `bgcolor` e `horizontal_alignment` só valem nessa largura. | Quando incomodar |
| Stack: mover pelo teclado | As setas não movem o componente; a posição é digitada no Inspector. Duplicar põe a cópia exatamente em cima do original. | 1.0 (acessibilidade) |
| Canvas: foco na barra de abas | O Tab do teclado pode parar na barra de abas do canvas. O Flet não tem como tirá-la do foco; F6 leva ao painel seguinte. | Com o grupo de foco no cliente |
| Canvas: seta do Select | A seta de um Select com valor aparece alguns pixels mais à direita que no app, porque ele é desenhado como um TextField. | Quando incomodar |
| Canvas: tema do app | O tema do canvas é só uma visualização; o app segue o do Windows. Falta fixar claro ou escuro como configuração do app, com efeito no runtime. | Quando fizer falta |
| Canvas: roda sobre um container com rolagem | A roda rola o container e não move o canvas, mesmo se tudo couber nele. Com `Ctrl`, dá zoom e também o rola. | Quando incomodar |
| Canvas: área do formulário em outras escalas | O que a borda e o título do Windows tomam da janela (14 × 38) foi medido a 125%. Em outras escalas, a área pode diferir até uns 2 px. | Quando incomodar |
| Canvas: caminho do componente | A proposta mostra `main_window / column1 / row1` no rodapé. A árvore já mostra onde ele está. | Quando fizer falta |
| Canvas: alça fora da tela | Soltar uma alça fora da área de design cancela a mudança, e o canvas não rola sozinho perto da borda. | Quando incomodar |
| Canvas: foco dos componentes novos | O canvas não pode receber foco, senão o Tab do inspetor cai num controle que será refeito. O Flet não tem como excluir uma área do foco, então `_take_no_focus` trata cada tipo de controle à parte. Cada componente novo que aceite foco precisa entrar ali. | A cada componente novo |
| CheckBox: rótulo longo | O Flet não quebra a linha do rótulo, e ele passa da borda. O guia ensina a pôr um Label ao lado. | Quando fizer falta |
| Image: arquivo trocado no disco | Uma imagem substituída por outra com o mesmo nome só aparece no designer depois de reabrir o Studio, porque o Flutter guarda a anterior. | Quando incomodar |
| Grupo de foco emprestado | O Flet não tem grupo de foco, e o Tab misturaria os painéis do designer. Um `RadioGroup` sem opções faz esse papel. Na próxima mudança do cliente, um controle próprio com `FocusTraversalGroup` e `ExcludeFocus` substitui isso e o `_take_no_focus`. | Próxima mudança do cliente |
| Preview: menu do Select | O menu aberto não acompanha o zoom: a 50% ele abre no tamanho normal, maior que o campo. A 100% está certo. | Quando incomodar |
| Preview ao lado do desenho | O preview fica no lugar da área de design. Vê-los lado a lado pede uma terceira janela. | Quando fizer falta |
| Preview: diálogo de altura automática | Puxar a altura o monta de novo, e o que foi digitado se perde. | Quando incomodar |
| Table: páginas vindas do banco | `page_size` cria só as linhas da página, mas `rows` precisa da lista inteira na memória. Para centenas de milhares de registros, cada página e a ordem teriam de vir do banco, com um evento. | Quando incomodar |
| Table: ordem pelo teclado e pelo código | Só o clique no cabeçalho ordena. O código pode entregar a lista já ordenada, mas a seta não aparece. | 1.0 (acessibilidade) |
| Table: conteúdo das células | Só texto, número e data: sem edição na célula, botões, imagens nem cor em uma célula só. | Quando fizer falta |
| Table: largura das colunas | A pessoa que usa o aplicativo não muda a largura arrastando o cabeçalho. | Quando fizer falta |
| Component Tree: rolar durante o arrasto | A árvore não rola sozinha quando o arrasto chega à borda. Num formulário longo, feche containers, use Alt+setas ou recorte e cole. | Quando fizer falta |
| `focus()` no CheckBox e no RadioGroup | O Flet não oferece como dar o foco a eles por código; só o `autofocus` funciona. | Quando o Flet oferecer |
| Table: barra vertical com rolagem horizontal | A barra vertical fica na borda direita do conteúdo, e só aparece quando se rola até lá. | Quando incomodar |
| Table: leitor de tela | O foco fica num campo invisível, que não anuncia a linha selecionada. | 1.0 (acessibilidade) |
| FormView: abas abertas pelo código | Uma tela em cada aba funciona com um FormView em cada Tab, no designer. O código não cria nem fecha abas, como um navegador faria. | Quando fizer falta |
| FormView: rolagem de uma Column ou Row | Uma tela que volta mostra as colunas com `scroll` no começo. A Table volta para onde estava. | Quando incomodar |
| FormView: abrir a tela pelo canvas | Um duplo clique na área não abre o formulário escolhido; é preciso abri-lo no Explorer. | Quando incomodar |
| Dialog: título pelo código | `title` e as outras propriedades da raiz só mudam no designer, também no Form. | Quando fizer falta |
| Mensagens: textos dos botões | `show_message` e `confirm` mostram sempre OK e Cancel. | Com a internacionalização |
| Teclas do app | O runtime usa `page.on_keyboard_event` para Esc, Enter e as setas da Table. Um app que troca esse evento pelo `.control` perde essas teclas. | 0.4 (tarefa 26) |
| Snap to grid e smart guides | Exigem posição por coordenadas, que só existe no container `Canvas` (requisitos §7.3). | Com o container `Canvas`, depois da 1.0 |
| Integração com Git | Indicadores no Explorer, branch na barra de status e ícone na barra de atividades. Fora do escopo da 1.0 (requisitos §21.4). | Depois da 1.0 |

### Studio: ir para definição (tarefa 12)

| Pendência | Detalhe | Quando |
|---|---|---|
| Propriedades dos componentes | F12 em `self.status.value` não acha nada: o Jedi não devolve a definição das propriedades declaradas só por anotação nos componentes do runtime. `self.status` funciona. | Quando fizer falta |
| Avançar (Alt+→) | Só existe a volta. O histórico também não guarda saltos do Problems, da busca nem a troca de abas. | Quando fizer falta |
| Histórico sem acompanhar mudanças | As posições guardadas não seguem edições (voltam para a mesma linha, limitada ao fim do arquivo) nem renomeações (voltar a um arquivo renomeado mostra o erro de arquivo inexistente). | Quando incomodar |
| *Models* auxiliares não são descartados | Cada arquivo consultado fica na memória do Monaco até o Studio fechar. Descartar os antigos se pesar. | Quando pesar |

### Studio: autocomplete (tarefa 11)

| Pendência | Detalhe | Quando |
|---|---|---|
| Cancelar pedidos velhos | Pedidos que o Monaco abandonou continuam no `pylsp` até a resposta; mandar `$/cancelRequest`. | Quando pesar |
| Documentação vazia em `self.<componente>` | O autocompletar mostra o texto do componente no nome da classe (`Label`), mas não em `self.status`: o Jedi não devolve a docstring de um atributo declarado só por anotação. As propriedades também não têm texto. | Quando fizer falta |
| Sugestões em strings e comentários | `quickSuggestions` fica no padrão do Monaco: nada abre sozinho dentro de strings e comentários (o Ctrl+Espaço abre). | Quando fizer falta |
| Parâmetros de métodos | O `pylsp` insere `nome($0)` para um parâmetro posicional (sem o nome dele) e só monta snippets nos 25 primeiros itens (`resolve_at_most`); `asyncio.wait_for` entra sem parâmetros. | Quando incomodar |
| Referência a handler ganha parênteses | `botao.on_click = self.on_cl…` completa para `self.on_click()`. Aceitar, ou ligar `include_function_objects` (item duplicado sem parênteses). | Quando incomodar |
| Cancelamento no Monaco | As entradas de `waiting` no `index.html` só saem com a resposta; o token de cancelamento é ignorado. O Python sempre responde em até 5 s. | Quando incomodar |
| Clique em Problems sem destaque | A linha da lista não muda de cor ao passar o mouse e não é alcançável pelo teclado. | 1.0 (acessibilidade) |

### Studio: language server (tarefa 9)

| Pendência | Detalhe | Quando |
|---|---|---|
| `pylsp` num Studio empacotado | O cliente abre `sys.executable -m pylsp`, que supõe um Python comum. O instalador precisa de outra forma de abrir o servidor. | 0.5 |
| Arquivos alterados fora das abas | Sem `workspace/didChangeWatchedFiles`: o Jedi lê esses arquivos do disco quando precisa. | Quando incomodar |
| `black` instalado sem uso | O `pylsp` 1.15 exige o `black` como dependência, mesmo sem o plugin de formatação. | Quando o `pylsp` deixar de exigir |
| Erros do `pylsp` sem log | O stderr do servidor só aparece no console quando o Studio desiste de reiniciar (últimas 50 linhas). Não há arquivo de log. | Quando incomodar |
| `pylsp` fora do Windows | O `Popen` do servidor não usa `start_new_session`, então o `kill_tree` (`killpg`) do Linux e do macOS falharia. | Etapa Linux |
| Ctrl e Shift no clique fora do Windows | `studio/keys.py` pergunta ao Windows quais teclas estão pressionadas. No Linux e no macOS, o clique seleciona sempre um componente só. | Etapa Linux |

### Studio: identidade visual (tarefa 8.1)

| Pendência | Detalhe | Quando |
|---|---|---|
| Tema de alto contraste | Só há Dark, Light e System; o alto contraste do Windows não é seguido. | 1.0 |
| Seleção na área de design usa o azul padrão do Material | `PRIMARY` é resolvido dentro do tema padrão do formulário, não no azul do Studio. Só cosmético. | Quando fizer falta |
| Ponto dourado na barra de status | O ponto de "Running" sobre o azul tem contraste abaixo de 3:1; o texto ao lado carrega o significado. | Quando fizer falta |
| Teste do pacote precisa do backend de build | `test_assets_are_packaged` roda `uv build`; sem o hatchling em cache, precisa de rede. | Quando fizer falta |

### Studio: designer e editor (tarefa 8)

| Pendência | Detalhe | Quando |
|---|---|---|
| Renomear só alcança a classe do formulário | Usos em outros arquivos (`dialog.name` em quem abriu o diálogo) e por `getattr` não mudam; o Studio não os lista. | Quando incomodar |
| Aviso de método inexistente não é ao vivo | O Inspector relê o código ao abrir o formulário, quando a janela do designer ganha o foco e depois das operações dele, não a cada tecla no editor. | Quando incomodar |
| `on_close` do Dialog | O diálogo só tem `on_load`; Esc e o botão de cancelar fecham sem perguntar. | Quando incomodar |
| Foco em Button, Table e TabView | `on_focus` e `on_blur` só existem nos campos (TextField, TextArea, Select, CheckBox). | Quando incomodar |

### Studio: busca (tarefa 7)

| Pendência | Detalhe | Quando |
|---|---|---|
| Regex catastrófica prende a thread | Um padrão como `(a+)+$` numa linha longa pode demorar muito; o cancelamento só age entre arquivos. A janela não trava, mas a thread continua até terminar o arquivo. | Quando fizer falta |
| `\r` sozinho conta linha diferente | Python separa linhas só no `\n` e o Monaco também no `\r` sozinho; num arquivo assim, o achado é selecionado na linha errada. | Quando fizer falta |
| Substituir em arquivo fechado não se desfaz | A troca grava direto no disco; a confirmação avisa, mas não há como voltar pelo Studio. Em arquivo aberto, o Ctrl+Z desfaz. | Quando fizer falta |
| Busca só dentro de uma linha | Um padrão que atravessa linhas não encontra nada. | Quando fizer falta |

### Studio: editor com abas (tarefa 6)

| Pendência | Detalhe | Quando |
|---|---|---|
| Quebras de linha misturadas viram uma só | Um arquivo com LF e CRLF misturados é salvo todo em CRLF depois de editado. Arquivo salvo sem edição não é regravado. | Quando fizer falta |
| Só UTF-8 e até 1 MB | Arquivos maiores ou em outra codificação não abrem (mensagem de erro). | Quando fizer falta |
| Cursor e rolagem não são lembrados | As abas voltam na próxima sessão, mas no começo do arquivo. | Quando fizer falta |
| "Reload" no aviso de salvar conta como salvo | Se o Reload falhar, o Run continua. O usuário já escolheu descartar as edições. | Sem prazo |

## Versão 0.1 (protótipo)

Itens encontrados durante a implementação e a aceitação da versão 0.1 (relatório em `desenvolvimento/aceitacao-0.1.md`).

### Studio: eventos e execução

| Pendência | Detalhe | Quando |
|---|---|---|
| Processo aberto pelo app continua vivo depois do Stop | O Stop fecha o app como o X, e um processo que ele abriu e deixou rodando não é encerrado junto. Antes, a árvore inteira era encerrada. | Quando incomodar |

### Runtime

| Pendência | Detalhe | Quando |
|---|---|---|
| Erro da tela sem o nome do componente | O Console mostra `Display error:` com a mensagem do Flutter, que não diz qual componente causou o erro. Alguns erros de layout nem chegam, porque o modo release não confere tudo (conteúdo que não cabe, por exemplo). | Quando incomodar |

### Qualidade e infraestrutura

| Pendência | Detalhe | Quando |
|---|---|---|
| Trechos de código dos documentos fora do ruff | `docs/` está excluído do ruff, porque o ruff 0.17 formata blocos de código em Markdown. | Sem prazo |

### Documentação

| Pendência | Detalhe | Quando |
|---|---|---|
| Imagens do guia feitas à mão | As capturas de `docs/guide/images/` vieram de um roteiro fora do repositório. Quando a interface mudar, é preciso refazê-las: `studio.png`, `designer.png`, `app.png`, `debug-error.png` e `debug-step.png`, no tema claro. | A cada mudança visual |
| Fim do Material for MkDocs | O tema do site só recebe correções até 05/05/2027. O sucessor é o Zensical, que lê o mesmo `mkdocs.yml`. | Antes de maio de 2027 |

### Idioma do Studio

| Pendência | Detalhe | Quando |
|---|---|---|
| Traduções do Studio | O formato está decidido (seção 21.6 dos requisitos): `pydei/studio/locales/<idioma>.json`, com as chaves de `strings.py` e o inglês como padrão. Faltam o carregamento, a escolha do idioma (que depende de uma tela de configurações), o teste das chaves e dos campos, e a primeira tradução (pt-BR). | Pós-1.0 |

## Versão 0.2

### Integração contínua

| Pendência | Detalhe | Quando |
|---|---|---|
| Mais testes de interface | O job `interface` do CI cobre o arrasto de um componente e a abertura de um app gerado. O editor não entra, porque o cliente do Studio não é compilado no CI. | Quando fizer falta |
| Inspector ao selecionar | Escolher um componente de outro tipo recria os campos do Inspector: cerca de 30 ms, sem depender do tamanho do formulário. Guardar os campos por tipo tiraria a maior parte. | Quando incomodar |
| TabView e Dialog no designer | Trocar a aba à vista, ou mudar uma propriedade do TabView ou do próprio Dialog, ainda redesenha tudo o que há dentro dele. | Quando incomodar |
| CI no Linux | O CI roda só em `windows-latest`. O core e o designer não dependem do Windows. | Com o suporte a Linux |

### Ambiente do projeto

| Pendência | Detalhe | Quando |
|---|---|---|
| Projeto preso ao caminho do workspace | O `[tool.uv.sources]` aponta para o `pydei-runtime` do workspace do Studio (editável). O projeto só roda em máquinas com o workspace nesse caminho; o Studio corrige o caminho ao abrir. | Publicação no PyPI (0.5) |
| Studio instalado fora do workspace não prepara ambientes | Sem o workspace, não há runtime para apontar; o Studio mostra `runtime_not_found` e desabilita o Run. | Publicação no PyPI (0.5) |
| `flet[desktop]` como dependência do runtime | Necessário para `python src/main.py` (RF-021). Conferir na estratégia de empacotamento se o `flet build`/`flet pack` precisa remover o `flet-desktop` do app gerado. | 0.5 |

### Execução e console

| Pendência | Detalhe | Quando |
|---|---|---|
| Cores que faltam no Console | Cor de fundo, itálico, 256 cores e uma cor que passa de uma linha para outra não são desenhados; o texto aparece sem eles. | Quando incomodar |
| Enxurrada colorida para a tela | 20.000 linhas coloridas de uma vez param o Studio por cerca de 1 s, porque cada trecho de cor é um `TextSpan`. | Quando incomodar |
| Mensagem do language server no fim dos testes | Às vezes a suíte do Studio passa e imprime `There is no current event loop`: em `test_trust.py`, a página simulada recebe um diagnóstico vindo de outra thread depois do teste. Só afeta os testes. | Quando incomodar |
| Restart demora quando o app trava a saída | Se o app não fecha os pipes em 2 s depois do Stop, as linhas atrasadas da execução antiga são descartadas. | Sem prazo |
| Saída atrasada depois do separador | Se o `join` de 2 s estourar, linhas da execução antiga podem aparecer depois do separador da nova, porque o contador de execução só muda no `start()`. | Sem prazo |

### Validação técnica do editor

| Pendência | Detalhe | Quando |
|---|---|---|
| Rótulo do editor no leitor de tela | Ao entrar no editor, o Narrador diz "inserir, inglês, ..." e não anuncia "Code editor", apesar do `ariaLabel` do Monaco e do `aria-label` no contêiner. A leitura das linhas funciona. Investigar o nome acessível do `textarea` do Monaco no WebView2 em textura e se o `lang="en"` da página causa o anúncio do idioma. | 1.0 (acessibilidade) |
| WebView no Linux e no macOS | O `webview_flutter_windows` só existe para Windows. A etapa Linux precisa de outro WebView para Flutter, ou do plano B (`code_forge`). | Etapa Linux |
| Avisos de terceiros do editor na distribuição | O Monaco (MIT, com `ThirdPartyNotices.txt`) e o `webview_flutter_windows` (BSD-3) vão junto com o Studio. O instalador precisa levar as licenças e os avisos. | 0.5 |
| Cliente do Studio baixado de uma release | Hoje quem desenvolve compila o cliente com `scripts/build_client.py` (cerca de 5 min na primeira vez). Publicar o cliente compilado numa release e baixá-lo. | 0.5 |
| Monaco obsoleto no build AMD | A página usa `min/vs/loader.js`, que o Monaco marcou como obsoleto. Migrar para o build ESM quando o AMD sumir (ver `docs/operacao/monaco.md`). | Quando o Monaco remover o AMD |
| Versão do `flet-cli` fora da impressão | Mudar as versões fixadas em `scripts/build_client.py` não força recompilar; usar `--force`. | Ao atualizar o Flet |
| Caminhos do `pydei-editor` só valem no workspace | `WEB_DIR` e `MONACO_DIR` partem da pasta do pacote no repositório; num wheel instalado não existem. | 0.5 (distribuição) |
| Atraso visível da tecla no Monaco | A medição (p95 de 4,4 ms) é interna ao JavaScript e não inclui a cópia da textura para o quadro do Flutter. | 1.0 |
