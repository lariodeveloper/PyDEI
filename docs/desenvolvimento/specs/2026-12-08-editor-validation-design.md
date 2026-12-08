# Validação técnica do editor — design

Tarefa 4 do `TAREFAS02.md`. Requisitos: RF-015, RF-016, §23.2 ("Recursos do editor de código além do `flet-code-editor`").

## Intenção

Antes de construir o editor (tarefas 6, 7, 11 e 12), decidir **qual base de editor consegue crescer, ao longo das versões, até um editor do nível do VS Code**. A 0.2 é só o primeiro degrau: a pergunta não é "dá para fazer o que a 0.2 pede?", e sim "esta base aguenta o que vem depois, ou vamos ter de trocá-la no meio do caminho?".

O resultado é uma **decisão escrita**, com evidências. Não é código de produto.

## Objetivos

- Comparar quatro candidatos contra uma lista de capacidades do nível do VS Code (abaixo).
- Confirmar na prática, por protótipos, os itens de maior risco dos dois finalistas, incluindo os cinco testes originais da tarefa.
- Medir o custo real do caminho "controle Flutter próprio" (`flet build`), para que ele seja um plano B com custo conhecido.
- Registrar a decisão e ajustar as tarefas 6, 7, 11 e 12 conforme ela.

## Fora do objetivo

- Construir o editor ou qualquer recurso dele (tarefas 6 em diante).
- Escolher o cliente LSP ou o `pylsp` (tarefa 9).
- Decidir o empacotamento dos apps gerados (§23.2, antes da 0.5). Aqui só se mede o `flet build` **do Studio**.

## Antiobjetivos (fracasso mesmo que "funcione")

- Escolher uma base que atende a 0.2 mas tem teto baixo conhecido (por exemplo, sem como ter vários cursores ou hover sem reescrever por dentro).
- Decidir com base só em documentação para itens que podem enganar (foco, atalhos, latência).
- Deixar código de protótipo virar código de produto.

## Restrições

- Flet fixado em **1.1.4** (`flet`, `flet-desktop`). Windows apenas.
- Dependências com licença permissiva. Ferramentas de análise embarcadas devem ser Python puro (RNF-014); isso **não** impede JavaScript estático de interface (Monaco), que roda no WebView e não precisa de Node.js em execução.
- `pydei.core` e `pydei.designer` continuam sem importar `flet`.
- **Decidido com o dono:** compilar o próprio Studio com `flet build` é aceitável. Isso mantém no páreo os candidatos 2 e 3.
- `spikes/` está no `.gitignore`: os protótipos não são versionados. **Toda evidência necessária precisa estar escrita neste documento** (números, versões, o que funcionou e o que não).

## Candidatos

1. **`flet-code-editor` como está** (sobre `flutter_code_editor`), com recursos montados em volta dele em Python/Flet. Lado Flutter já incluído no cliente desktop 1.1.4; falta o pacote Python `flet-code-editor`.
2. **Controle Flutter próprio**: fork do `flutter_code_editor`, ou extensão Flet sobre outro editor Flutter (por exemplo `re_editor`). Exige `flet build` do Studio.
3. **Editor do zero** (em Flutter, como extensão Flet). Exige `flet build`.
4. **Monaco num WebView** (`flet_webview`, incluído no cliente 1.1.4; Windows via WebView2). Monaco é o editor do VS Code, MIT. O Python conversa com ele por mensagens (JavaScript ↔ Python).

## Abordagens consideradas para a investigação

- **A) Protótipo de tudo:** dados práticos para todos, mas caro, e um protótipo não mostra a viabilidade de um editor do zero.
- **B) Funil: papel primeiro, protótipo nos finalistas, mais um "hello" de `flet build`.** ← **escolhida pelo dono.** Gasta esforço onde há incerteza; os itens que o papel pode errar são confirmados em protótipo.
- **C) Apostar só no Monaco:** mais rápido se der certo, mas um problema sério do WebView só apareceria no fim e sem comparação.

## Lista de capacidades (critério de avaliação)

Para cada candidato e cada item, uma classificação:
**Nativo** (o candidato faz) · **Em volta** (dá para montar sem mexer nele) · **Por dentro** (exige fork/código Flutter) · **Impossível** · **Desconhecido**.

*Decisão de quem escreveu (ajustável):* "Desconhecido" não elimina. Mas um item da 0.2 (C1–C8, C13, C18) não pode terminar a etapa 2 como "Desconhecido" para um finalista: ou é confirmado em protótipo, ou o finalista perde. Itens de "depois" podem ficar "Desconhecido", desde que isso esteja escrito na decisão.

**Limites de aprovação** (*decisão de quem escreveu*; RNF-004/005 só cobrem autocomplete e diagnósticos):
- digitar com 2 000 linhas: a tecla aparece na tela sem atraso perceptível (alvo < 50 ms; medido por cronômetro de eventos ou, se não der, por gravação de tela);
- rolar 2 000 linhas sem travadas visíveis; 10 000 linhas só registra o resultado, não elimina;
- ida e volta Python ↔ JavaScript (Monaco): p95 < 50 ms, para não comer o orçamento de 500 ms do autocomplete;
- abrir um arquivo de 2 000 linhas: < 1 s.

| # | Capacidade | Versão em que importa |
|---|---|---|
| C1 | Destaque de sintaxe Python e indentação automática | 0.2 |
| C2 | Lista de sugestões junto ao cursor, aberta por "." e Ctrl+Espaço, navegação por teclado | 0.2 |
| C3 | Atalhos com o editor em foco (Ctrl+Espaço, F12, Ctrl+F, Ctrl+S, Alt+←) sem o editor engolir a tecla | 0.2 |
| C4 | Diagnósticos: marca na margem **e** sublinhado no texto, com a mensagem visível | 0.2 |
| C5 | Selecionar um intervalo e rolar até uma linha a partir do Python | 0.2 |
| C6 | Desempenho: arquivo de 2 000 linhas (abrir, digitar, rolar) e de 10 000 linhas | 0.2 / depois |
| C7 | Edições incrementais (saber o que mudou sem reenviar o texto inteiro) | 0.2 (LSP `didChange`) |
| C8 | Preservar o texto exato (CRLF, BOM, tabs) no ida e volta | 0.2 |
| C9 | Hover (texto ao passar o mouse) e ajuda de assinatura | depois |
| C10 | Vários cursores e seleção em coluna | depois |
| C11 | Decorações e textos inline (inlay hints, realce de ocorrências) | depois |
| C12 | Margem com breakpoints clicáveis e linha atual do depurador | depuração |
| C13 | Busca e substituição com realce de todos os resultados | 0.2 (tarefa 7) |
| C14 | Minimapa | depois |
| C15 | Visão de diferenças lado a lado | depois |
| C16 | Atalhos configuráveis pelo usuário | depois |
| C17 | Acessibilidade com leitor de tela (Narrador/NVDA) | 1.0 (RNF de acessibilidade) |
| C18 | Tema seguindo o Studio (claro/escuro) | 0.2 |
| C19 | Custo de manutenção: quem mantém, ritmo de releases, licença, acoplamento a versões do Flet | sempre |

## Etapas

### Etapa 1 — Avaliação no papel

Ler documentação e código-fonte de `flet-code-editor` (Python e Dart), `flutter_code_editor`, `re_editor`, `flet_webview`/`webview_flutter_windows` e da API do Monaco. Preencher a tabela C1–C19 para os quatro candidatos. Para o candidato 3, uma estimativa de esforço (ordem de grandeza) para chegar a C1–C13. Registrar licença e versão de cada peça.

**Saída:** a tabela preenchida e a escolha dos **dois finalistas**, com o motivo. Se o papel já eliminar claramente um candidato, dizer por quê.

### Etapa 2 — Protótipos dos dois finalistas

Em `spikes/editor-<candidato>/`, fora do workspace (`uv run --with ...`, sem alterar `pyproject.toml`). Cada protótipo mede, no mínimo:

- os cinco testes originais: sugestões junto ao cursor (C2), atalhos em foco (C3), 2 000 linhas (C6), mensagem dos diagnósticos (C4), selecionar e rolar até uma linha (C5);
- C17 com NVDA (obrigatório);
- os itens de maior risco ainda "Em volta" ou "Desconhecido" após a etapa 1, entre C7, C9, C10 e C12;
- para o Monaco: latência de ida e volta Python ↔ JavaScript (mediana e p95 de 100 mensagens), foco do teclado entre o WebView e o resto do Studio, e se ele funciona offline (arquivos do Monaco locais, sem CDN).

Medições de tempo com números, e a máquina onde foram feitas.

### Etapa 3 — "Hello" de controle Flutter próprio

Uma extensão Flet mínima (um widget Flutter qualquer, com uma propriedade e um evento) usada por um app Flet compilado com `flet build windows`. Mede: o que precisou ser instalado, tempo do primeiro build e de um build incremental, tamanho da saída, e se o Studio poderia ser distribuído assim. Também mede **o ciclo de desenvolvimento**: se dá para continuar usando `uv run pydei-studio` a partir do código, apontando para um cliente compilado uma vez (só recompilando quando o código Dart muda), e o que isso muda no CI (tarefa 1). Não é um editor.

## Decisão e onde registrá-la

Ao final, uma seção **Resultados** é acrescentada a este documento, com a tabela, as medições e a decisão: qual base, por quê, o que fica "em volta" e o plano B. Depois:

- requisitos §23.1: a decisão; §23.2: remover ou reescrever o item do editor;
- especificação técnica §13: a decisão técnica;
- `TAREFAS02.md`: ajustar as tarefas 6, 7, 11 e 12 (escopo, perguntas, e se a escolha do candidato 2/3 acrescenta uma tarefa de `flet build` do Studio);
- `docs/pendencias.md`: o que ficou sem medir.

A decisão segue a ordem: o candidato que chega a C1–C13 com menos "Por dentro" e sem "Impossível"; desempate forte por C17 (acessibilidade), depois C19.

**Decidido com o dono:**
- **A base definitiva é construída já na 0.2.** Não há transição (por exemplo, `flet-code-editor` agora e troca depois). Se o vencedor exigir `flet build` do Studio, a 0.2 ganha essa tarefa, e as tarefas 6, 7, 11 e 12 são reescritas sobre a base escolhida.
- **C17 (leitor de tela) é desempate forte, com teste obrigatório na etapa 2** em ambos os finalistas (NVDA lê a linha atual e o texto digitado). Só elimina um candidato se o leitor de tela não ler nada do editor.

## Deixado para quem executa

- Escolha do editor Flutter alternativo ao `flutter_code_editor` no candidato 2 (além do `re_editor`, outros que apareçam na pesquisa).
- Organização interna dos protótipos e do código de medição.
- Os itens de risco exatos da etapa 2, a partir do resultado da etapa 1.

## Resultados

### Etapa 1 — papel (2026-12-08)

**Achados que mudam o quadro:**

- **`flet-webview` 1.1.4 não funciona no Windows.** A tabela de plataformas do pacote marca Windows como ❌, e o código Dart (`webview_windows_and_linux.dart`) só devolve `ErrorControl("Webview is not yet supported on this Platform.")`. O candidato 4 (Monaco) só é possível com **uma extensão Flet própria** sobre um WebView para Windows (`webview_flutter_windows`, WebView2 desenhado em textura). Logo, ele também exige `flet build`.
- **Surgiu um editor Flutter que não estava na lista: `code_forge`** (MIT, 12.2.0, um mantenedor, 172 estrelas, publicação "unverified uploader"). Ele traz cliente LSP próprio (stdio ou WebSocket), completion, hover, ajuda de assinatura, tokens semânticos, inlay hints, busca e substituição, vários cursores, margem configurável (`GutterBuilder`), minimapa, dobra, atalhos remapeáveis e `scrollToLine`, e diz aguentar mais de 1 milhão de linhas (estrutura *rope*). Passa a ser a base do candidato 2, no lugar do `re_editor` (MIT, desenha só as linhas visíveis, mas sem busca, hover ou vários cursores próprios).
- **O `flet-code-editor` 1.1.4 tem teto baixo** (ver o código Dart em `flet_code_editor/lib/src/code_editor.dart`):
  - Cada tecla manda o **texto inteiro** para o Python (`updateProperties({"value": ...})` mais o evento `change` com o valor).
  - O `CodeField` fica dentro de um `SingleChildScrollView`, sem virtualização nem controle de rolagem exposto.
  - A edição é um `TextField` com uma seleção só, então vários cursores exigiriam reescrever o núcleo.
  - O `flutter_code_editor` tem issue aberta de lentidão acima de "algumas centenas de linhas" (akvelon #255).
  - Não expõe nenhum evento de teclado.
  - Ponto forte: por ser `EditableText`, deve ter a melhor acessibilidade dos quatro.
- **Pré-requisitos de build nesta máquina:** Build Tools 2022 com C++ instaladas; Flutter SDK ausente (o `flet build` baixa); **Modo de Desenvolvedor desligado**. O `flet_code_editor` 1.1.4 pede `flutter >= 3.47.0`.

**Peças:**

| Peça | Versão | Licença | Mantenedor |
|---|---|---|---|
| `flet-code-editor` (Python + Dart) | 1.1.4 | Apache-2.0 | equipe Flet |
| `flutter_code_editor` (fork `flet-dev`, ramo `material-ui`) | git | Apache-2.0 | Akvelon / equipe Flet |
| `flet-webview` | 1.1.4 | Apache-2.0 | equipe Flet — sem Windows |
| `code_forge` | 12.2.0 | MIT | um desenvolvedor (heckmon) |
| `re_editor` | 0.8.0 | MIT | Reqable |
| `webview_flutter_windows` | 1.3.2 (usada na etapa 2) | BSD-3 | fork mantido de `webview_windows` |
| Monaco | a fixar na etapa 2 | MIT | Microsoft |

**Tabela de capacidades.** Candidatos: 1 = `flet-code-editor`; 2 = extensão própria sobre `code_forge`; 3 = do zero; 4 = Monaco em extensão própria de WebView2. N = Nativo, V = Em volta, D = Por dentro, I = Impossível, ? = Desconhecido.

| # | 1 | 2 | 3 | 4 | Fonte / observação |
|---|---|---|---|---|---|
| C1 sintaxe e indentação | N | N | D | N | `highlight` em 1; README do `code_forge`; API Monaco |
| C2 sugestões junto ao cursor | ? | V | D | N | 1: popup só com `autocomplete_words` filtrado pelo prefixo; não se sabe se abre após "." ou com Ctrl+Espaço. 2: popup nativo, falta saber se aceita sugestões vindas do Python sem o LSP dele. 4: `registerCompletionItemProvider` |
| C3 atalhos com foco no editor | ? | V | ? | ? | 1: sem eventos de tecla; depende do `page.on_keyboard_event` do Flet. 2: a extensão própria repassa as teclas. 4: o WebView2 tem foco nativo próprio; quem recebe a tecla é incerto |
| C4 diagnósticos com mensagem e sublinhado | D | N | D | N | 1: ícone na margem com `message`, sem sublinhado. 4: `setModelMarkers` |
| C5 selecionar e rolar até a linha | ? | N | D | N | 1: `selection` sim, sem API de rolagem. 2: `scrollToLine`. 4: `revealLineInCenter` |
| C6 desempenho com 2 000 linhas | ? | N | D | N | 1: issue #255 aberta, sem virtualização, texto inteiro por tecla. 2: *rope*, alega 1M+ linhas (não medido) |
| C7 edições incrementais | D | V | D | N | 1: manda sempre o texto inteiro. 4: `onDidChangeModelContent` traz as mudanças |
| C8 texto exato (CRLF, BOM, tabs) | V | V | V | V | Em todos, o Python tira o BOM e o CRLF ao carregar e os repõe ao salvar, como o `ensure_method` já faz |
| C9 hover e assinatura | D | N | D | N | |
| C10 vários cursores | I | N | D | N | 1: `TextField` com uma seleção só; exige reescrever o núcleo |
| C11 decorações inline | D | N | D | N | |
| C12 margem com breakpoints | D | N | D | N | 2: `GutterBuilder`. 4: *glyph margin* |
| C13 busca com realce | D | N | D | N | |
| C14 minimapa | D | N | D | N | |
| C15 diff lado a lado | D | D | D | N | 2: só decorações de diff do git. 4: `DiffEditor` |
| C16 atalhos configuráveis | V | N | D | N | |
| C17 leitor de tela | ? (provável N) | ? | D | ? (risco alto) | 1: `EditableText` tem semântica. 2: desenho próprio, não documentado. 4: WebView2 desenhado em textura fora da árvore de acessibilidade da janela Flutter; nada documentado |
| C18 tema | N | N | D | N | |
| C19 manutenção | equipe Flet, teto baixo | 1 desenvolvedor, versões *major* frequentes | todo o custo é nosso | Monaco estável; a ponte WebView é nossa | |

**Candidato 3 (do zero):** estimativa de **6 a 12 meses** de trabalho para chegar a C1–C13 com qualidade (*rope*, layout de linhas, IME, seleção, desfazer, rolagem virtual, acessibilidade). O `code_forge` já entrega isso e pode receber um fork se for preciso; assim, o candidato 3 não traz nada que o 2 com fork não traga.

**Contagem em C1–C13:**
- Candidato 1: 6 "Por dentro" e 1 "Impossível" (C10). **Eliminado.**
- Candidato 2: 0 "Por dentro".
- Candidato 3: 13 "Por dentro". **Eliminado.**
- Candidato 4: 0 "Por dentro", mas com dois "?" de alto risco (C3 foco e teclas, C17).

**Finalistas: 2 (`code_forge`) e 4 (Monaco em WebView2 próprio).** Os dois exigem extensão Flet própria e `flet build`.

**Pergunta aberta para a decisão:** o `code_forge` tem cliente LSP próprio. Se for usado, a tarefa 9 (cliente LSP em Python) muda de natureza: o `pylsp` falaria direto com o lado Dart. Avaliar na etapa 2 se as sugestões e os diagnósticos podem vir do Python (mantendo a tarefa 9) ou se o melhor é usar o cliente dele.

### Etapa 3 — `flet build` de controle próprio (2026-12-08)

Executada antes da etapa 2, porque os dois finalistas exigem extensão própria. Máquina: Intel Core i5-13450HX, 32 GB, Windows 11; `flet`/`flet-cli`/`flet-desktop` 1.1.4.

**Montagem do protótipo** (`spikes/editor-flet-build/`):
- A extensão é um pacote Python com `flet_hello/__init__.py`, que declara `@ft.control("Hello")` com `text: str` e `on_tap`.
- O lado Flutter fica em `flutter/flet_hello/`, com `pubspec.yaml` e `lib/flet_hello.dart`, que exporta uma `Extension extends FletExtension`. É a mesma estrutura do `flet_code_editor`.
- O wheel é montado com hatchling (`packages = ["flet_hello", "flutter"]`).
- O app depende da extensão por `file:///` e declara `[tool.flet.app] path = "src"`.

**Resultado:** o widget aparece, `on_tap` chega ao Python e a mudança de `text` redesenha o controle.

| Medida | Valor |
|---|---|
| Pré-requisitos | Build Tools 2022 com C++ (já instaladas); Modo de Desenvolvedor do Windows (ligado nesta tarefa, exige administrador); Flutter 3.47.9, baixado pelo próprio `flet build` em `~/flutter/3.47.9` (3,1 GB) |
| Primeira execução (instalar o Flutter) | ~495 s |
| Primeiro build completo | 327 s |
| Saída `build/windows` | 85 MB (inclui o Python embutido) |
| Rebuild só com Python alterado | 31 s (desnecessário no dia a dia, ver abaixo) |
| Rebuild com Dart alterado | 110 s |

**Ciclo de desenvolvimento: funciona.** O `flet_desktop` procura primeiro um `build/windows/*.exe` na pasta atual e o usa como cliente. Rodar `python src/main.py` a partir do código-fonte abriu o executável compilado, com o Python do ambiente de desenvolvimento (confirmado pelo `sys.executable` no log), e a extensão funcionou. Assim, o `uv run pydei-studio` continua sendo o ciclo normal: o cliente só é recompilado quando o código Dart muda.

**Armadilha:** o `flet build` reaproveita `build/site-packages` e `build/flutter-packages`. Mudar o Dart da extensão, subir a versão dela ou mexer no `pyproject.toml` do app **não** basta: o build continuou com o Dart antigo. É preciso apagar essas duas pastas antes de recompilar. O script de build do Studio deve fazer isso.

**CI (tarefa 1):** os testes de Python não abrem o cliente e não mudam. Compilar o cliente no CI exigiria Flutter (cacheável) num runner Windows com Visual Studio, e só valeria rodar quando o Dart mudasse.

**Distribuição do Studio:** passaria a ser o executável do `flet build` (85 MB ou mais, com Python embutido), no lugar de `uv run` com o cliente baixado. Isso antecipa uma parte da decisão de empacotamento (§23.2).

**Achado lateral:** cliques sintéticos (`mouse_event` do Win32) não chegaram nem ao botão do Flet nem ao controle próprio, mas teclas sintéticas (`keybd_event`) chegaram. Isso importa para testes automáticos de interface do Studio.

### Etapa 2 — `code_forge` em extensão própria (2026-12-08)

Mesma máquina da etapa 3.

**Protótipo** (`spikes/editor-codeforge/`):
- Extensão Flet `CodeForgeEditor` sobre o `code_forge` **11.7.1**. A 12.x exige Dart 3.14, e o Flutter 3.47.9 do Flet 1.1.4 traz Dart 3.13.7.
- O app roda a partir do código-fonte com o cliente compilado (ciclo da etapa 3).
- O build com o `code_forge` passou na primeira tentativa: 191 s.
- O lado Dart mede o atraso de cada tecla: do `KeyDownEvent` ao quadro seguinte depois da mudança de texto (`addPostFrameCallback`).

| Teste | Resultado |
|---|---|
| T1 (C2) sugestões junto ao cursor | **Passou.** `.` dispara um evento para o Python, e o Python responde com o método `suggest(items)`, que preenche `suggestionsNotifier`. A lista abre junto ao cursor (acima dele quando falta espaço embaixo), as setas navegam, Enter aceita (`self.` + `center` → `self.center`) e Esc fecha. Com `enableLocalSuggestions=false` e sem LSP, as sugestões vêm só do Python. |
| T2 (C3) atalhos com foco no editor | **Passou.** Um `HardwareKeyboard.instance.addHandler` na extensão recebe Ctrl+Espaço, F12, Ctrl+F, Ctrl+S e Alt+← e os repassa ao Python, podendo consumi-los. O `page.on_keyboard_event` do Flet também vê todas as teclas. Tab e Enter ficam no editor. Clicar no `TextField` do Flet leva o foco e as teclas para ele. |
| T3 (C4) diagnósticos | **Parcial.** Sublinhado ondulado (vermelho para erro, amarelo para aviso), número da linha colorido e marca no minimapa: tudo nativo via `DiagnosticLine`. **A mensagem ao passar o mouse só aparece com o LSP do próprio `code_forge` configurado** (`_fetchHoverContent` retorna se `lspConfig == null`). Armadilha: o desenho só escuta mudanças de `diagnosticsNotifier` e ignora o valor que já estava lá quando o editor foi criado. |
| T4 (C5) selecionar e rolar até a linha | **Passou.** `scrollToLine(1499)` mais `controller.selection` selecionou `"  # ===="` na linha 1500 e a trouxe para a tela. |
| T5 (C6) desempenho | **Passou com folga.** 2 000 linhas (73 KB): abre em 78–87 ms, tecla com mediana de 12,0 ms, p95 de 16,5 ms e máximo de 64 ms (69 teclas). 10 000 linhas (372 KB): abre em 61 ms, p95 de 16,0 ms no meio e 14,8 ms no fim. |
| T6 (C6/C7) colar 2 000 linhas | **Passou.** Depois de colar (146 128 caracteres), a resposta seguinte chegou ao Python e digitar continuou com p95 de 15,3 ms. C7: o controlador só avisa "mudou"; a diferença (prefixo e sufixo comuns) é calculada no Dart antes de enviar. Fica "Em volta". |
| T7 (C8) CRLF, BOM e tabs | **Passou.** CRLF e tabs voltaram intactos; só faltou o BOM, que o Python tira ao ler e repõe ao salvar. |
| T8 (C17) leitor de tela | **Inconclusivo, com indício negativo.** O NVDA não está instalado. Com o Narrador ligado, a árvore UIA da janela mostra só um painel `FLUTTERVIEW`, **inclusive num app Flet mínimo com `TextField` no cliente padrão**, então a sonda não mede nem o Flet. O código do `code_forge` 11.7.1 não usa `Semantics` (0 ocorrências): o conteúdo do editor não deve ser lido. **Falta um teste de escuta manual** (dono, com Narrador ou NVDA). |
| T9 | Não se aplica (só Monaco). |
| T10 (C18) tema | **Passou parcialmente.** Trocar `editorTheme` em tempo de execução muda o texto, mas a margem continua escura: precisa de `gutterStyle` próprio. A fonte padrão não é monoespaçada: precisa de `textStyle`. |
| T11 (C10) vários cursores | **Passou.** Alt+clique em três linhas e digitar inseriu o texto nas três. |
| T11 (C9) hover e assinatura | Exigem o LSP do `code_forge` (ver T3). |

**Outros achados:**
- O `code_forge` lança versões várias vezes por semana (11.x de outubro a novembro, 12.x em dezembro de 2026) e acompanha o Dart mais novo. Como o Flet fixa o Flutter, o PyDEI ficaria algumas versões atrás e precisaria fixar a versão exata ou manter um fork.
- Os dados de eventos da extensão vão como texto JSON: com `ControlEventHandler`, um dicionário vira evento "personalizado", e as chaves desconhecidas se perdem.
- O roteiro de teste precisa chamar `SetProcessDPIAware` e mandar o código de varredura (scan code) das teclas. Sem isso, cliques e Ctrl não chegam ao Flutter (corrige o "achado lateral" da etapa 3).

**Classificação final (candidato 2):** C1 N · C2 V · C3 V · C4 N com LSP dele, D sem · C5 N · C6 N · C7 V · C8 V · C9 N com LSP dele · C10 N · C11 N · C12 N (`GutterBuilder`, pela documentação) · C13 N · C17 ? (provavelmente ruim) · C18 V.

### Etapa 2 — Monaco em WebView2 próprio (2026-12-08)

**Protótipo** (`spikes/editor-monaco/`):
- Extensão Flet `MonacoEditor` sobre o `webview_flutter_windows` **1.3.2** (BSD-3, WebView2 desenhado em textura) e o Monaco **0.58.0** (MIT, carregador AMD `vs/loader.js`, 18 MB minificado).
- O Monaco é servido de uma pasta local pelo host virtual `https://pydei.monaco/` (`addVirtualHostNameMapping`), sem rede nem CDN, com CSP `default-src 'self'`.
- A ponte é JSON: JavaScript → `chrome.webview.postMessage` → Dart → evento Flet → Python. No caminho inverso, Python → método Flet → `postWebMessage` → JavaScript. As requisições levam um `id` e são respondidas com `reply`.
- Build: 253 s.

| Teste | Resultado |
|---|---|
| T1 (C2) sugestões junto ao cursor | **Passou.** `registerCompletionItemProvider` com `triggerCharacters: ['.']` devolve uma *promise* resolvida pela resposta do Python. A lista abre junto ao cursor, com ícones; setas, Enter (`self.center`) e Esc funcionam. Ctrl+Espaço é nativo. Por padrão o Monaco também pede sugestões a cada letra (`quickSuggestions`), o que é configurável. |
| T2 (C3) atalhos com foco no editor | **Passou, com ressalva.** F12, Ctrl+S e Alt+← registrados com `editor.addCommand` chegam ao Python. **Com o foco no WebView, o Flutter não recebe nenhuma tecla** (nem `page.on_keyboard_event`, nem `HardwareKeyboard`): os atalhos globais do Studio precisam ser registrados também dentro do Monaco. Clicar num controle Flet devolve o foco ao Flutter. **O Tab a partir de um controle Flet não entra no editor**: o percurso de foco do Flutter pula o WebView, e a extensão precisa de um `Focus` que chame `focus()` do controlador. |
| T3 (C4) diagnósticos | **Passou.** `setModelMarkers` desenha o sublinhado ondulado, as marcas na régua e no minimapa, e mostra a mensagem ao passar o mouse ("spike error on line 10", com "View Problem"). |
| T4 (C5) selecionar e rolar | **Passou.** `setSelection` mais `revealLineInCenter` centraliza a linha 1500. |
| T5 (C6) desempenho | **Passou.** 2 000 linhas: `setValue` em 25 ms, pronto para o Python em 44 ms. 10 000 linhas: 31 ms e 42 ms. Tecla (do `keydown` ao `requestAnimationFrame`, medido dentro do JavaScript): mediana de 2,4 ms e p95 de 4,4 ms com 2 000 linhas; p95 de 3,8 ms com 10 000. **Não inclui** a cópia da textura do WebView2 para o quadro do Flutter, que essa medição não alcança (não houve atraso visível). |
| T6 (C6/C7) colar 2 000 linhas | **Passou.** Digitar depois de colar: p95 de 4 ms, máximo de 41 ms, e o pedido de estatísticas seguinte chegou ao Python. A diferença em si não foi enviada ao Python no protótipo. C7 nativo: `onDidChangeModelContent` entrega as mudanças. Rolagem nos dois finalistas: só observada (sem travadas visíveis), não medida. |
| T7 (C8) CRLF, BOM e tabs | **Passou.** O modelo detectou `crlf` e `getValue` devolveu CRLF; faltou só o BOM, que é tratado no Python. |
| T8 (C17) leitor de tela | **Inconclusivo.** Com o Narrador ligado, a árvore UIA continua mostrando só `FLUTTERVIEW`, a mesma situação do Flet puro. O WebView2 em textura não aparece como filho na árvore. **Falta o teste de escuta manual.** |
| T9 ponte e rede | **Passou.** Ida e volta Python → Dart → JavaScript → Dart → Python, 100 mensagens: p50 de 0,35 ms, p95 de 0,53 ms e máximo de 0,67 ms. **Sem rede: não testado com a rede desligada.** É inferido do host virtual local mais a CSP `default-src 'self'`; a confirmação fica para a tarefa 4.1. |
| T10 (C18) tema | **Passou.** `monaco.editor.setTheme('vs')` troca tudo (texto, margem e minimapa) junto com o tema do Flet. |
| T1 (resto) janela redimensionada e cursor na última linha visível | Feito depois da revisão final. Com a janela em 900×600, digitar `self.` na última linha visível abre a lista dentro da janela, acima do cursor. **Ao voltar para 1400×850, uma faixa no fim da área do editor ficou com o desenho antigo** (textura não redesenhada) no momento da captura. Verificar na tarefa 4.1. No `code_forge`, o redimensionamento não foi testado. |
| T11 | Vários cursores, hover, minimapa, *sticky scroll*, busca (Ctrl+F abre o *find widget* nativo) e diff são nativos no Monaco. Margem com breakpoints: *glyph margin* nativa (não prototipada). |

**Classificação final (candidato 4):** C1 N · C2 N · C3 V · C4 N · C5 N · C6 N · C7 N · C8 V (BOM) · C9 N · C10 N · C11 N · C12 N · C13 N · C14 N · C15 N · C16 N · C17 ? · C18 N.

### Decisão

**Base escolhida: Monaco num WebView2, dentro de uma extensão Flet própria do PyDEI. Plano B: `code_forge`, também em extensão própria.**

**Aplicação da regra:**
- **"Por dentro" em C1–C13:** o Monaco não tem nenhum. O `code_forge` tem dois (C4, a mensagem do diagnóstico, e C9, o hover) **no desenho do PyDEI, com o cliente LSP em Python (tarefa 9)**, porque o `code_forge` só mostra essas mensagens com o próprio cliente LSP em Dart. Só haveria empate se o PyDEI trocasse o cliente em Python pelo do `code_forge`. **O Monaco vence já no primeiro critério**, e C17 e C19 só confirmam.
- **C17 (desempate forte):** inconclusivo para os dois. A sonda automática não enxerga nem um `TextField` do Flet, e o teste de escuta fica pendente. Pela leitura do código, o `code_forge` não tem nenhuma semântica de acessibilidade. O Monaco tem suporte a leitor de tela no navegador, mas não se sabe se ele atravessa a textura. **Não desempata.**
- **C19 (manutenção):** também favorece o Monaco.
  - O Monaco é o editor do VS Code, mantido pela Microsoft, com uma API que muda pouco (embora ainda numerada 0.x), e cobre nativamente C14–C16, inclusive o diff que o `code_forge` não tem.
  - O `code_forge` tem um mantenedor, várias versões por semana e uma *major* a cada dois meses, mais ou menos, e já exige um Dart mais novo que o do Flet. O PyDEI ficaria preso a versões antigas ou num fork.
  - Com o Monaco, o cliente LSP continua em Python, sem Flet e testável (tarefa 9 como planejada): os *providers* do Monaco pedem os dados ao Python. Com o `code_forge`, hover e mensagens exigiriam o cliente LSP em Dart.

**O que fica "em volta" (trabalho da 0.2):**
- A ponte JSON entre Python e JavaScript.
- Os atalhos globais do Studio espelhados como *keybindings* do Monaco, porque o Flutter não vê teclas com o WebView em foco.
- A entrada no editor pelo Tab.
- O BOM, tratado no Python.
- O Monaco empacotado dentro do Studio.

**Riscos aceitos (ver `docs/pendencias.md`):**
1. A acessibilidade do conteúdo do WebView2 em textura é desconhecida.
2. O `webview_flutter_windows` só existe para Windows. Linux e macOS precisarão de outro WebView para Flutter, o que é risco na etapa Linux; o plano B (`code_forge`, Flutter puro) não tem esse problema.
3. O WebView2 Runtime é necessário: vem no Windows 11 e em quase todo Windows 10 atualizado.
4. O processo do WebView2 consome memória à parte (não medido).

**Consequências:**
- O Studio passa a ser executado com um cliente Flet compilado pelo `flet build` (etapa 3). O ciclo `uv run pydei-studio` continua, recompilando o cliente só quando o Dart muda.
- As tarefas 6, 7, 11 e 12 são reescritas sobre o Monaco, e entra uma tarefa nova antes da 6: "Cliente do Studio com extensões próprias".
