# Tarefas da versão 0.2

A versão 0.2 entrega o **editor de código com language server, a execução e o console** (requisitos §21.8). A partir dela, o PyDEI passa a ser usado para criar aplicações de teste.

Este arquivo divide a 0.2 em partes menores. Cada parte é especificada, planejada, implementada, testada e revisada sozinha, e entra no `develop` por uma pull request própria. Quando todas estiverem prontas, a versão vai para o `main` por uma release do git flow.

## Como executar cada tarefa

1. **Branch:** `git flow feature start <slug>`, criada a partir do `develop`. Use `git flow bugfix start <slug>` para correções.
2. **Brainstorming:** rode o `superpowers:brainstorming` com o texto da tarefa (objetivo, escopo e perguntas abertas). Leia antes as seções indicadas dos requisitos e da especificação.
3. **Spec:** grave em `docs/desenvolvimento/specs/AAAA-MM-DD-<slug>-design.md`.
4. **Plano:** `superpowers:writing-plans`, gravado em `docs/desenvolvimento/plans/AAAA-MM-DD-<slug>.md`.
5. **Implementação:** em TDD, seguindo o plano.
6. **Fechamento:**
   - Registre em `docs/pendencias.md` o que ficou para depois.
   - Atualize os requisitos (§23) e a especificação quando uma decisão mudar.
   - Marque a tarefa como concluída na tabela abaixo.
7. **Pull request:** abra a PR para o `develop` (não para o `main`) e faça o merge depois da revisão.

Depois da última tarefa, a release segue estes passos:

```bash
git flow release start 0.2.0
# ajustes finais de versão e changelog, se houver
git flow release finish 0.2.0      # faz o merge em main e develop e cria a tag
git push origin main develop --tags
```

## Situação

| # | Tarefa | Requisitos | Depende de | Situação |
|---|---|---|---|---|
| 1 | Integração contínua | §9.2 da spec 0.1, RNF-015 | — | Concluída |
| 2 | Ambiente Python do projeto | RF-017, RF-021, spec 0.1 §2.2 | 1 | Concluída |
| 3 | Execução e console | RF-017, RNF-006 | 2 | Concluída |
| 4 | Validação técnica do editor | RF-015, RF-016, §23.2 | 1 | Concluída |
| 4.1 | Cliente do Studio com extensões próprias | decisão da tarefa 4 | 4 | Concluída |
| 5 | Explorador de arquivos do projeto | §3.1 ("gerenciar arquivos") | 1 | Concluída |
| 6 | Editor com abas | RF-015 | 4.1, 5 | Concluída |
| 7 | Busca e substituição | RF-015 | 6 | Concluída |
| 8 | Integração entre designer e editor | RF-013, RF-014, §12 | 6 | Concluída |
| 8.1 | Identidade visual do Studio | §8 (Studio), RNF de usabilidade | 8 | Concluída |
| 9 | Cliente do language server | RF-016, RNF-014 | 2, 6 | Concluída |
| 10 | Diagnósticos | RF-016, RNF-005 | 9 | Concluída |
| 11 | Autocomplete | RF-016, RNF-004 | 6, 9 | Concluída |
| 12 | Ir para definição | RF-016 | 9 | Concluída |
| 13 | Pendências da 0.1 marcadas para a 0.2 | `docs/pendencias.md` | 3, 6 | Concluída |
| 13.1 | Correções rápidas de pendências | `docs/pendencias.md` | 13 | Concluída |
| 13.2 | Redesenho da janela principal | §8 (Studio), RNF de usabilidade | 13.1 | Concluída |
| 13.3 | Biblioteca de componentes | §7.4 | 13.1 | Concluída |
| 13.4 | Redesenho do inspetor | §7.6, RF-007 | 13.3 | Concluída |
| 14 | Guia do usuário em inglês | §19.6, §23.1 | 3, 12 | Concluída |
| 15 | Aceitação e release 0.2.0 | todos acima | 1–14 | Concluída |

Algumas tarefas podem andar em paralelo quando não dependem uma da outra: por exemplo, a 3 e a 5, ou a 10 e a 12.

---

## 1. Integração contínua

**Objetivo:** cada PR para o `develop` roda testes, cobertura e lint automaticamente. Isso vem antes de tudo porque é o que dá segurança para mesclar tarefas pequenas.

**Escopo:**
- GitHub Actions no Windows, com Python 3.12 e 3.14:
  - `uv run pytest`;
  - cobertura de 100% em `pydei.core` e `pydei.designer`;
  - `ruff check` e `ruff format --check`;
  - `mkdocs build --strict`.
- Badge de CI no `README.md`.
- Proteção opcional das branches `develop` e `main`.

**Fora do escopo:** builds de instalador e publicação no PyPI (0.5).

**Perguntas para o brainstorming:**
- Rodar também no Linux, já que o Core e o Designer não dependem do Windows, ou só no Windows por enquanto?
- Os testes que abrem processos do Flet (por exemplo, `test_runner`) funcionam no runner do GitHub, ou precisam ser marcados e pulados ali?
- Exigir o CI verde para mesclar?

**Pronto quando:** uma PR de teste mostra todas as verificações verdes, e uma falha proposital deixa a PR vermelha.

## 2. Ambiente Python do projeto

**Objetivo:** cada projeto roda no próprio ambiente virtual, com as próprias dependências, e não no interpretador do Studio. Isso vale para o app e, mais tarde, para o language server (§12).

**Escopo:**
- Criar ou reaproveitar o `.venv` do projeto com `uv` ao abrir ou criar um projeto.
- Instalar o `pydei-runtime` nesse ambiente.
- Configurar o interpretador do projeto em `[tool.pydei]` (RF-026).
- Fazer o Run usar o interpretador do projeto.
- Tratar o erro de ambiente ausente ou quebrado, com mensagem e opção de recriar.

**Fora do escopo:** gerenciar dependências do usuário pela interface (adicionar pacotes) e Python embutido no Studio (RNF-013, que é da 0.5).

**Perguntas para o brainstorming:**
- **De onde vem o `pydei-runtime`**, enquanto ele não está no PyPI? Opções: caminho local do workspace (instalação editável), wheel gerada pelo Studio, ou publicar no TestPyPI ou PyPI já agora. Isso também resolve a pendência de `uv run` em projeto gerado.
- O Studio exige o `uv` instalado, ou leva o `uv` junto?
- Quando o ambiente é criado: ao criar o projeto, ao abrir, ou no primeiro Run? Como mostrar o progresso?

**Pronto quando:** um projeto novo ganha o seu `.venv`, o Run usa esse ambiente, e `uv run python src/main.py` funciona dentro do projeto.

## 3. Execução e console

**Objetivo:** executar, parar e reiniciar o app pelo Studio, vendo a saída e os erros num console (RF-017).

**Escopo:**
- Painel de console com stdout e stderr do app em tempo real.
- Erros e tracebacks destacados.
- Botão para limpar o console.
- Run, Stop e Restart. O Restart para o app e executa de novo.
- Indicação de "em execução" na barra de ferramentas.
- Trazer a janela do app para a frente ao executar (pendência da 0.1).
- Medir o tempo até a janela aparecer (RNF-006: até 5 s).

**Fora do escopo:**
- Configurações de execução com argumentos e variáveis (§13.1, "selecionar configurações"), a menos que o brainstorming decida trazer uma versão mínima.
- Debugger (0.3).

**Perguntas para o brainstorming:**
- Onde fica o console na janela: painel inferior fixo, ou recolhível?
- Clicar numa linha de traceback abre o arquivo no editor? Isso depende da tarefa 6 e pode virar parte da tarefa 8.
- Limite de linhas guardadas no console?
- Como mostrar o erro de layout do Flutter que vira caixa cinza (pendência do runtime)?

**Pronto quando:** o `examples/hello` executa, mostra os `print` no console, um erro proposital aparece destacado, e Restart e Stop funcionam.

## 4. Validação técnica do editor

**Objetivo:** antes de construir o editor, confirmar o que o `flet-code-editor` 1.1.4 consegue fazer e decidir como suprir o que falta. É uma tarefa de investigação, com protótipos descartáveis em `spikes/`. O resultado é uma decisão registrada na especificação, não código de produto.

**O que já se sabe:**
- O `CodeEditor` tem `value`, `selection`, `on_change`, `on_selection_change`, `issues` (marcas por linha na margem), `autocomplete` com uma lista fixa de palavras (`autocomplete_words`), `read_only`, dobra de código e temas.
- Ele já vem no cliente desktop do Flet que usamos.
- Ele **não** tem sugestões por posição do cursor, ir para definição, busca e substituição nem breakpoints na margem (§23.2).

**Escopo:**
- Protótipos que medem:
  - como mostrar uma lista de sugestões perto do cursor, sabendo a posição só em caracteres;
  - como capturar atalhos (Ctrl+Espaço, F12, Ctrl+F) com o editor em foco;
  - desempenho com arquivos de 2 000 linhas;
  - se as marcas de diagnóstico mostram a mensagem;
  - como selecionar e rolar até uma linha (para ir para definição e para a busca).
- Uma decisão escrita: usar o `flet-code-editor` com recursos montados em volta dele, ou outra alternativa.

**Perguntas para o brainstorming:**
- Se a lista de sugestões perto do cursor não for possível, aceitamos um painel de sugestões fixo, ou buscamos outra solução (por exemplo, um controle Flutter próprio, o que exigiria `flet build`)?
- O que pesa mais se for preciso escolher: autocomplete bom ou editor leve?

**Pronto quando:** a especificação tem a decisão, com o resultado de cada protótipo, e as tarefas 6, 7, 11 e 12 são ajustadas conforme ela.

**Resultado (2026-12-08):** a base é o **Monaco num WebView2**, dentro de uma extensão Flet própria; o plano B é o `code_forge`. Medições, riscos e a regra aplicada em `docs/desenvolvimento/specs/2026-12-08-editor-validation-design.md`.

## 4.1. Cliente do Studio com extensões próprias

**Objetivo:** o Studio passa a rodar num cliente Flet compilado com `flet build`, que inclui a extensão do editor (Monaco num WebView2), sem perder o ciclo `uv run pydei-studio`.

**Escopo:**
- Pacote da extensão (Python + `flutter/`), no lugar e com a licença decididos no brainstorming.
- Script de build do cliente que apaga `build/site-packages` e `build/flutter-packages` antes de compilar (o `flet build` reaproveita a extensão antiga).
- `uv run pydei-studio` usando o cliente compilado (`build/windows/*.exe` na pasta de onde o Studio roda, verificado na tarefa 4; `FLET_VIEW_PATH`, a verificar).
- Monaco embutido (arquivos locais, host virtual, sem rede) e a ponte JSON Python ↔ JavaScript com requisição/resposta por `id`.
- Pré-requisitos documentados para quem desenvolve o PyDEI: Build Tools com C++, Modo de Desenvolvedor, Flutter baixado pelo `flet build`.
- CI: o que roda sem o cliente (testes de Python) e se o cliente é compilado no CI.
- Pendências da tarefa 4: teste de escuta com leitor de tela (Narrador ou NVDA), memória do WebView2, editor sem rede e redesenho ao redimensionar. **Se o leitor de tela não ler nada do Monaco, a decisão da tarefa 4 é reaberta** (plano B: `code_forge`).

**Perguntas para o brainstorming:**
- Em qual pacote fica a extensão (`pydei-studio` ou um pacote novo) e onde ficam os arquivos do Monaco?
- O cliente compilado é versionado, baixado de uma release, ou compilado na máquina de quem desenvolve?

**Pronto quando:** `uv run pydei-studio` abre o Studio com um editor Monaco funcionando com a rede desligada, o script de build recompila o cliente quando o Dart muda, e o teste com leitor de tela e a medição de memória estão registrados.

## 5. Explorador de arquivos do projeto

**Objetivo:** ver e abrir os arquivos do projeto dentro do Studio, para editar módulos além dos formulários (`models/`, `services/`).

**Escopo:**
- Árvore de pastas e arquivos do projeto.
- Abrir: `.pydeiform` no designer, `.py` e outros arquivos de texto no editor.
- Criar, renomear e apagar arquivos e pastas, com confirmação antes de apagar.
- Ignorar `.venv`, `__pycache__` e o que estiver no `.gitignore`.
- Mostrar os `_ui.py` como gerados, somente leitura.

**Fora do escopo:** integração com o Git.

**Perguntas para o brainstorming:**
- O explorador substitui o menu "Open Form" ou convive com ele?
- Onde fica: uma aba junto da árvore de componentes, ou um painel separado?
- Renomear um formulário pelo explorador renomeia os três arquivos e a classe? Isso também é uma pendência da 0.1.

**Pronto quando:** dá para navegar no `examples/hello`, abrir cada tipo de arquivo no lugar certo, e criar, renomear e apagar arquivos.

## 6. Editor com abas

**Objetivo:** editar código Python no Studio com destaque de sintaxe e várias abas (RF-015, exceto a busca).

**Escopo:**
- Área central com abas, onde o designer de cada formulário e cada arquivo aberto são abas.
- Editor Monaco (tarefa 4.1) em cada aba de arquivo: destaque de sintaxe Python e indentação automática são nativos.
- Tema do Monaco (`vs`/`vs-dark`) seguindo o tema do Studio.
- Salvar (Ctrl+S) e marca de alteração não salva por aba. Com o foco no Monaco o Flutter não recebe teclas: os atalhos do Studio são registrados também como *keybindings* do Monaco.
- Entrar no editor pelo Tab (o percurso de foco do Flutter pula o WebView).
- Fechar aba perguntando sobre alterações não salvas.
- Preservar a codificação e as quebras de linha do arquivo: o Monaco mantém CRLF; o BOM é tirado e reposto no Python, como o `ensure_method` já faz.
- Detectar quando o arquivo foi alterado fora do Studio e oferecer recarregar.

**Fora do escopo:** busca (tarefa 7) e recursos do language server (tarefas 9 a 12).

**Perguntas para o brainstorming:**
- Designer e código do mesmo formulário ficam em abas separadas, ou numa aba com alternância "Design / Code", como no Delphi (F12)?
- O que acontece com o layout atual de painéis (paleta, árvore e Inspector) quando a aba ativa é código?
- Tema e fonte do editor: seguir o tema do Studio, sem configuração por enquanto?

**Pronto quando:** dá para abrir, editar e salvar vários arquivos em abas, os bytes não alterados são preservados, e uma alteração feita fora do Studio é detectada.

## 7. Busca e substituição

**Objetivo:** procurar e substituir texto no arquivo aberto (RF-015).

**Escopo:**
- O *find widget* do Monaco já faz busca (Ctrl+F) e substituição (Ctrl+H), com próximo/anterior, contagem, maiúsculas, palavra inteira, regex e substituir tudo. A tarefa é integrá-lo (textos em inglês, atalhos, tema) e testá-lo, não reimplementá-lo.
- Busca em todos os arquivos do projeto, se entrar na 0.2: lógica sem Flet, testável e com cobertura, abrindo o resultado no Monaco.

**Fora do escopo:** reimplementar a busca dentro do arquivo.

**Perguntas para o brainstorming:**
- A busca em todos os arquivos entra na 0.2?

**Pronto quando:** buscar e substituir funciona no editor, e a lógica tem testes.

## 8. Integração entre designer e editor

**Objetivo:** o fluxo RAD completo: criar um evento no Inspector leva direto ao método no editor (§12, "integração com o sistema de eventos").

**Escopo:**
- "Create" no Inspector e duplo clique num componente: abrem o `.py` do formulário e posicionam o cursor no método do evento.
- Quando o método já existe, apenas navegar até ele.
- **Coordenar as edições do mesmo `.py`:** o designer insere métodos com `ensure_method` enquanto o arquivo pode estar aberto no editor com alterações não salvas. É preciso definir quem vence e como evitar perder código (RF-014).
- Rever a pendência "ligação do evento gravada mesmo se a edição do `.py` falhar".

**Perguntas para o brainstorming:**
- Com o `.py` aberto e alterado no editor, o designer insere o método no texto do editor (sem salvar) ou salva o editor antes de inserir?
- O `ensure_method` passa a trabalhar sobre texto em memória, além de arquivo?

**Pronto quando:** criar um evento abre o método no editor, e nenhuma combinação de edições pelo designer e pelo editor perde código. Isso precisa de testes para os casos de conflito.

## 8.1. Identidade visual do Studio

**Objetivo:** deixar o Studio com aparência de IDE profissional, usando IDEs consolidadas como referência (sem copiar nenhuma).

**Escopo:**
- Pesquisar a aparência de IDEs consolidadas (layout, densidade, cores, barra de atividades, abas, painéis).
- Tema do Studio (claro e escuro) com `frontend-design`: cores, tipografia, espaçamentos, barra de atividades, abas, painéis e diálogos das duas janelas.
- Ícones próprios para a barra lateral (Explorer, Search e os que vierem) e uma logo do PyDEI (janela, sobre, instalador mais tarde).
- Licença compatível de qualquer fonte ou recurso usado.

**Perguntas para o brainstorming:**
- Que IDEs servem de referência, e o que de cada uma?
- Os ícones são SVG desenhados à mão, ou uma família aberta (Lucide, Codicons) adaptada?
- A logo segue alguma ideia (Python, Delphi, RAD)?

**Pronto quando:** as duas janelas usam o tema novo, a barra lateral usa os ícones próprios e a logo aparece na janela e no "About".

## 9. Cliente do language server

**Objetivo:** a base de comunicação com o `pylsp` (python-lsp-server com Jedi e pyflakes, em Python puro, RNF-014), em processo separado e usando o ambiente do projeto (§12).

**Escopo:**
- Iniciar o `pylsp` com o interpretador do projeto (tarefa 2), instalando-o no ambiente de ferramentas adequado.
- Conversa JSON-RPC via stdio: `initialize`, `didOpen`, `didChange`, `didSave`, `didClose` e `shutdown`.
- Reiniciar quando o processo morrer, e encerrar com o Studio.
- Cliente sem Flet, testável, com um servidor falso nos testes.

**Fora do escopo:**
- Os recursos em si (tarefas 10 a 12).
- Modo restrito para projetos não confiáveis (0.4). A especificação deve registrar que o `pylsp` não pode carregar plugins do projeto.

**Perguntas para o brainstorming:**
- O `pylsp` roda no `.venv` do projeto (precisa ser instalado lá, misturando ferramentas e dependências do app) ou num ambiente de ferramentas do Studio, apontado para o `.venv` do projeto via configuração do Jedi? A segunda opção mantém o projeto limpo.
- Em qual pacote fica o cliente: `pydei-designer`, `pydei-studio` ou um pacote novo, `pydei-lsp`? Licença MIT em qualquer caso, porque não vai junto com os apps.
- Usar uma biblioteca pronta de cliente LSP (licença permissiva e Python puro) ou um cliente mínimo próprio?

**Pronto quando:** o Studio inicia o `pylsp` para o projeto aberto, mantém os documentos sincronizados com as abas, e se recupera quando o processo cai.

## 10. Diagnósticos

**Objetivo:** mostrar erros e avisos do pyflakes no editor enquanto se digita (RF-016).

**Escopo:**
- Receber `publishDiagnostics` e mostrar no Monaco com `setModelMarkers` (sublinhado, régua, minimapa e mensagem ao passar o mouse são nativos).
- Um resumo dos problemas por arquivo, por exemplo um contador na aba.
- Atualizar até 1 s depois do fim da digitação (RNF-005), com teste de desempenho automatizado (§19.4).

**Perguntas para o brainstorming:**
- Painel "Problems" com a lista de todos os erros do projeto, ou só por arquivo?
- Mostrar diagnósticos também nos arquivos `_ui.py` gerados?

**Pronto quando:** um erro de sintaxe ou nome indefinido aparece em até 1 s e some quando é corrigido.

## 11. Autocomplete

**Objetivo:** sugestões por contexto vindas do Jedi (RF-016), na forma decidida pela tarefa 4.

**Escopo:**
- `registerCompletionItemProvider` do Monaco pedindo ao Python, que chama `textDocument/completion` no `pylsp` ("." e Ctrl+Espaço; a lista, a navegação e o aceite são nativos do Monaco).
- Decidir `quickSuggestions` (o Monaco pede sugestões a cada letra por padrão).
- Sugestões de componentes do formulário (`self.status.`), que já funcionam porque o `_ui.py` tem um atributo tipado por componente.
- Meta: até 500 ms em 95% das solicitações (RNF-004), com teste de desempenho.

**Perguntas para o brainstorming:**
- Mostrar a documentação da sugestão selecionada? O §12 cita documentação contextual, mas o RF-016 não exige.
- Abrir as sugestões sozinho enquanto se digita, ou só com "." e Ctrl+Espaço?

**Pronto quando:** digitar `self.` num formulário lista os componentes, e digitar `self.status.` lista as propriedades, dentro da meta de tempo.

## 12. Ir para definição

**Objetivo:** navegar para a definição de um símbolo (RF-016).

**Escopo:**
- F12 e Ctrl+clique chamam `textDocument/definition` pelo `registerDefinitionProvider` do Monaco (Ctrl+clique e "Peek" são nativos).
- Abrir o arquivo em outra aba quando a definição estiver em outro arquivo.
- Definições fora do projeto, em bibliotecas, abrem em modo somente leitura.
- Voltar para a posição anterior (Alt+←).

**Perguntas para o brainstorming:**
- Ir para definição de um evento no `.pydeiform` (método ligado ao componente) entra aqui ou na tarefa 8?

**Pronto quando:** F12 sobre um símbolo leva à definição, inclusive em outro arquivo, e Alt+← volta.

## 13. Pendências da 0.1 marcadas para a 0.2

**Objetivo:** fechar o que `docs/pendencias.md` deixou para a 0.2 e não foi absorvido por outra tarefa.

**Escopo (conferir em `docs/pendencias.md` antes de começar):**
- Diálogo de alterações não salvas com Salvar, Descartar e Cancelar. Com várias abas, ele passa a ser necessário.
- `main.py` gerado aprovado pelo ruff, para tirar `examples/` da exclusão do ruff.
- Ligação de evento gravada mesmo se a edição do `.py` falhar, se a tarefa 8 não tiver resolvido.
- Janela do app atrás do Studio, se a tarefa 3 não tiver resolvido.

**Pronto quando:** esses itens foram resolvidos ou têm uma decisão registrada, e `docs/pendencias.md` está atualizado.

## 13.1. Correções rápidas de pendências

**Objetivo:** resolver, antes da release, as pendências pequenas que fazem perder código ou deixam o usuário sem resposta.

**Escopo:** aviso ao apagar arquivo com aba alterada, salvar sem resposta do editor, app que não inicia, tema System, seleção do `pass`, Stop sem travar a interface, permissões do CI e textos sem uso (spec `2026-12-24-quick-fixes-design.md`).

**Pronto quando:** esses itens saíram de `docs/pendencias.md`.

## 13.2. Redesenho da janela principal

**Objetivo:** mostrar mais informação por tela e pôr as ações onde o mouse está. Proposta em `docs/desenvolvimento/propostas/2026-12-24-redesign/explorer.png`.

**Escopo:**
- Explorer: linhas de 24 a 28 px, ícones por tipo de arquivo, setas de expansão e linhas de indentação, menu no botão direito, ações só ao passar o mouse, marca de arquivo alterado, `_ui.py` agrupado sob o form e item do arquivo aberto selecionado.
- Barra de ferramentas: Run menor, escolha do arquivo a executar, seleção do interpretador Python e dicas com os atalhos.
- Painel inferior: redimensionável e recolhível.

**Fica para depois:** debug (0.3) e Git (depois da 1.0), em `docs/pendencias.md`.

**Pronto quando:** esses itens funcionam nos temas escuro e claro.

## 13.3. Biblioteca de componentes

**Objetivo:** transformar a paleta numa biblioteca com busca, ícones e categorias recolhíveis. Proposta em `componentes.png`.

**Fica para depois:** componentes novos (0.4).

**Pronto quando:** os 5 componentes atuais aparecem com ícone, são achados pela busca e podem ser arrastados para o form.

## 13.4. Redesenho do inspetor

**Objetivo:** separar as propriedades em categorias, com um editor próprio para cada tipo que existe hoje. As propriedades alteradas ficam em negrito, com opção de restaurar o padrão. Proposta em `object_inspector.png`.

**Fica para depois:** propriedades de aparência e os editores de cor, fonte e espaçamento (0.4).

**Pronto quando:** as propriedades atuais aparecem por categoria e restaurar devolve o valor padrão.

## 14. Guia do usuário em inglês

**Objetivo:** o primeiro guia do usuário, em inglês, previsto a partir da 0.2 (§23.1), publicado no MkDocs.

**Escopo:**
- Instalação.
- Criar um projeto.
- Designer: paleta, área de design, árvore e Inspector.
- Eventos sync e async.
- Editor.
- Executar e console.
- Rodar o app sem o Studio.

**Perguntas para o brainstorming:**
- O site MkDocs hoje é `pt-BR`, e o guia é em inglês. Fazer dois idiomas no mesmo site (plugin i18n) ou uma seção em inglês no site atual?
- Publicar no GitHub Pages já na 0.2?

**Pronto quando:** `mkdocs build --strict` passa, e o guia cobre o roteiro completo do `examples/hello`.

## 15. Aceitação e release 0.2.0

**Objetivo:** verificar a versão inteira e publicá-la no `main` pela release do git flow.

**Escopo:**
- Critérios de aceitação da 0.2, escritos no começo desta tarefa a partir de RF-015, RF-016 e RF-017 e das metas RNF-004, RNF-005 e RNF-006.
- Montar um app de teste de ponta a ponta usando apenas o PyDEI (§21.8).
- Relatório `docs/desenvolvimento/aceitacao-0.2.md`.
- Suíte completa em Python 3.12 e 3.14, cobertura e ruff.
- Versão `0.2.0` nos `pyproject.toml` dos pacotes.
- `git flow release start 0.2.0` e `finish`, depois o push de `main`, `develop` e da tag.

**Pronto quando:** a tag `0.2.0` está no `main`, e o relatório de aceitação mostra todos os critérios atendidos.

---

## Fora da versão 0.2

| Item | Versão |
|---|---|
| Debugger e breakpoints na margem | 0.3 |
| Modo de confiança do projeto, inclusive o modo restrito do language server | 0.4 ou antes, se o Studio passar a abrir projetos de terceiros |
| Formatação de código, mypy e documentação contextual completa | Pós-1.0 (§12 os cita, mas o RF-016 não exige) |
| Undo/redo, copy/paste e preview no designer | 0.4 |
| CLI, build de instalador e Python embutido no Studio | 0.5 |
