# Tarefas da versão 0.4

A versão 0.4 entrega o **designer completo e os componentes da versão 1.0** (requisitos §21.8): undo/redo, copy/paste, seleção múltipla, preview, propriedades de aparência e os dez componentes que faltam. Ela também resolve as pendências marcadas para a 0.4, inclusive o modo de confiança do projeto.

Este arquivo divide a 0.4 em partes menores, como o `TAREFAS03.md` fez com a 0.3. Cada parte é especificada, planejada, implementada, testada e revisada sozinha, e entra no `develop` por uma pull request própria. Quando todas estiverem prontas, a versão vai para o `main` por uma release do git flow.

## Como executar cada tarefa

1. **Branch:** `git flow feature start <slug>`, criada a partir do `develop`. Use `git flow bugfix start <slug>` para correções.
2. **Brainstorming:** rode o `superpowers:brainstorming` com o texto da tarefa (objetivo, escopo e perguntas abertas). Leia antes as seções indicadas dos requisitos e da especificação.
3. **Spec:** grave em `docs/desenvolvimento/specs/AAAA-MM-DD-<slug>-design.md`.
4. **Plano:** `superpowers:writing-plans`, gravado em `docs/desenvolvimento/plans/AAAA-MM-DD-<slug>.md`.
5. **Implementação:** em TDD, seguindo o plano. O que muda a tela é conferido no Studio real.
6. **Fechamento:**
   - Registre em `docs/pendencias.md` o que ficou para depois, e retire o que foi resolvido.
   - Atualize os requisitos (§23) e a especificação quando uma decisão mudar.
   - Atualize o guia (`docs/guide/`) quando o uso do Studio mudar. As tabelas de componentes do guia são conferidas por um teste.
   - Marque a tarefa como concluída na tabela abaixo.
7. **Pull request:** abra a PR para o `develop` (não para o `main`) e faça o merge depois da revisão.

Os passos da release estão na tarefa 30.

## Situação

| # | Tarefa | Requisitos | Depende de | Situação |
|---|---|---|---|---|
| 1 | Validação técnica dos componentes e do canvas | RF-011, §7.2 | — | Concluída |
| 2 | Tipos de propriedade e propriedades comuns | RF-007, RF-011, RF-024 | 1 | Concluída |
| 3 | Editores do Object Inspector | RF-007, §7.6 | 2 | Concluída |
| 4 | Undo/redo | RF-008 | — | Concluída |
| 5 | Copy/paste e seleção múltipla | RF-009, §7.2 | 4 | Concluída |
| 6 | Designer pelo teclado | RNF-011, §19.7 | 5 | Concluída |
| 7 | Componentes simples | RF-011 | 2, 3 | Concluída |
| 8 | Componentes de layout | RF-011, §9 | 1, 2, 3 | Concluída |
| 9 | Table e Dialog | RF-011 | 1, 2, 3 | Concluída |
| 10 | Canvas: aparência e navegação | RF-004, §7.2 | 1, 8 | Concluída |
| 11 | Preview | RF-010 | 7, 8 | Concluída |
| 12 | Eventos e métodos em sincronia | RF-013, RF-014, §10.1 | 4 | Concluída |
| 13 | Renomear formulários | §7.5 | — | Concluída |
| 14 | Abrir projetos e modo de confiança | RF-001, RF-002, RF-003, §16.1 | — | Concluída |
| 15 | Busca, abas e janelas | RF-015 | — | Concluída |
| 16 | Desempenho do designer e testes de interface | RNF-002, RNF-003, RNF-019, §19.5 | 5, 8, 10 | Concluída |
| 17 | Projeto padrão | RF-001, §5.1 | 14 | Concluída |
| 18 | Projeto customizado | RF-001, §5.1 | 17 | Concluída |
| 19 | Configuração do projeto | RF-026, §5.2 | 17, 18 | Concluída |
| 20 | Campo de data | RF-011, §8.1 | 2, 3 | Concluída |
| 21 | Campo de número e valor | RF-011 | 20 | Concluída |
| 22 | Máscara no TextField | RF-011 | 21 | Concluída |
| 23 | Select com valor e busca | RF-011 | 7 | Concluída |
| 24 | Table: ordenar, formatar, colorir e selecionar várias | RF-011 | 9, 20, 21 | Concluída |
| 25 | Telas na mesma janela | RF-011, §23.2 | 9 | Concluída |
| 26 | Menu, barra de ferramentas e atalhos | RF-011, §8.1 | 24, 25 | Concluída |
| 27 | Escolher arquivos e pastas | RF-011 | — | Concluída |
| 28 | Componentes de apoio | RF-011, §8.1 | 7 | Concluída |
| 28a | Explorer, abas e fim do depurador | RF-015 | 28 | Concluída |
| 28b | Menu Database e testes | — | 28a | Concluída |
| 28c | Cores no Console | RF-017 | 28b | Concluída |
| 28d | Correções do tutorial: árvore, eventos e diálogos | RF-005, RF-013 | 28c | Concluída |
| 28e | Teclas de uma tabela que saiu da tela | RF-005 | 28d | Concluída |
| 29 | Guia: designer e componentes | §19.6 | 3–12, 14, 17–28 | Pendente |
| 30 | Aceitação e release 0.4.0 | todos acima | 1–29 | Pendente |

A tarefa 1 vem antes dos componentes, porque o resultado dela pode mudar as tarefas 2, 8, 9 e 10. As tarefas 4, 13, 14 e 15 não dependem dela e podem entrar a qualquer momento.

---

## 1. Validação técnica dos componentes e do canvas

**Objetivo:** antes de construir, confirmar como o Flet 1.1.4 atende os componentes que faltam e o canvas novo. É uma tarefa de investigação, com protótipos descartáveis em `spikes/`. O resultado são decisões registradas na especificação, não código de produto.

**O que já se sabe:**
- O Flet 1.1.4 tem `GridView`, `ResponsiveRow`, `Stack`, `Tabs`, `Checkbox`, `Dropdown`, `Image`, `DataTable`, `AlertDialog` e `InteractiveViewer`.
- O designer põe faixas de inserção entre os filhos de Column e Row. Isso não serve direto para uma grade, uma pilha ou abas.
- Uma coluna com rolagem em volta dos `Draggable` impediu o arrasto de começar. Por isso a paleta não rola, e ela vai transbordar com mais componentes.
- O registro só tem propriedades de tipo texto, inteiro e booleano. Select, Table e TabView precisam de listas.

**Escopo:** protótipos que respondam:
- Qual controle do Flet serve a cada componente: Grid, Stack, ScrollView, TabView, TextArea, CheckBox, Select, Image, Table e Dialog?
- Como soltar um componente dentro de Grid, Stack e TabView no modo de design, e como mostrar uma aba que não é a primeira?
- Como mostrar um Dialog no designer, se no app ele aparece por cima da janela?
- Arrastar da paleta e entre containers funciona com a área em zoom e com pan? E numa paleta com rolagem?
- Dá para desenhar alças, contornos e etiquetas por cima do componente selecionado sem mudar o layout dele?
- O app pode ter tema claro ou escuro próprio dentro do canvas, sem seguir o Windows?

**Resultado:** nenhum componente ficou bloqueado. Decisões e medições em `docs/desenvolvimento/specs/2026-12-25-components-validation-design.md`.

**Pronto quando:** a especificação tem a decisão de cada componente e do canvas, com o resultado de cada protótipo, e as tarefas 2, 8, 9 e 10 estão ajustadas conforme ela.

## 2. Tipos de propriedade e propriedades comuns

**Objetivo:** o Core e o runtime passam a aceitar as propriedades de que o designer completo e os componentes novos precisam. É a base das tarefas 3, 7, 8 e 9.

**Escopo:**
- Tipos novos no registro: cor, espaçamento e valor vazio ("automático") para tamanhos.
- Tamanho: largura, altura, mínimo e máximo (§7.2).
- Espaçamento: margem e *padding*.
- Aparência: cor de fundo, cor do texto e raio.
- Tipografia: fonte, tamanho e negrito onde houver texto.
- `visible` e `semantics_label` (RF-024).
- Validação, serialização determinística e JSON Schema dos tipos novos.
- Atributos tipados na classe gerada, para o autocomplete.
- Os formulários existentes abrem e, salvos sem alteração, ficam idênticos byte a byte.

**Resultado:** ver `docs/desenvolvimento/specs/2026-12-25-property-types-design.md`. O tipo lista foi para a tarefa 7, e as propriedades de Grid e Stack, para a 8.

**Perguntas para o brainstorming:**
- Todos os componentes ganham todas as propriedades comuns, ou só as que fazem sentido para cada um?
- O `schema_version` muda para 2? Um arquivo da 0.4 aberto na 0.3 teria um erro claro, mas seria preciso escrever a migração da versão 1.
- A cor é um valor fixo (`#253142`), um papel do tema (`primary`) ou os dois? O valor fixo não acompanha o tema escuro.

**Pronto quando:** um app com cor, margem, tamanho e rótulo acessível definidos no `.pydeiform` aparece certo, e as propriedades também podem ser mudadas pelo código com a tela atualizada.

## 3. Editores do Object Inspector

**Objetivo:** editar as propriedades novas sem digitar o valor à mão (RF-007).

**Escopo:**
- Seletor de cor, com o texto da cor também editável. Como no Delphi: lista das cores do tema, valor hexadecimal e uma paleta.
- Seletor de fonte, com as fontes instaladas no Windows, e editor de espaçamentos (os quatro lados juntos ou separados).
- Tamanho com a opção "automático".
- Categorias Appearance, Typography e Accessibility.
- Restaurar o valor padrão, como hoje.

**Perguntas para o brainstorming:**
- O Flet não tem seletor de cor próprio. Paleta pronta com campo de texto, ou um seletor completo feito no Studio?
- Com as propriedades novas, a lista ficou longa. Uma aba **Favorites** com as mais usadas, como no Lazarus, um campo de busca de propriedades, os dois ou nenhum?

**Resultado:** ver `docs/desenvolvimento/specs/2026-12-25-inspector-editors-design.md`. Paleta pronta com campo de texto, e busca em vez de favoritas.

**Pronto quando:** cada propriedade da tarefa 2 tem um editor, e um valor inválido mostra o erro sem perder o que foi digitado.

## 4. Undo/redo

**Objetivo:** desfazer e refazer qualquer operação do designer (RF-008).

**O que já se sabe:** toda mudança do formulário passa por `StudioState.apply`, então há um ponto único para guardar o estado anterior.

**Escopo:**
- Ctrl+Z, Ctrl+Y e Ctrl+Shift+Z na janela do designer, com botões.
- Desfazer adicionar, mover, apagar, renomear e mudar propriedades.
- A seleção volta junto.
- Digitar numa propriedade conta como uma mudança só.
- O formulário deixa de aparecer como alterado quando volta ao estado salvo.

**Perguntas para o brainstorming:**
- Criar um evento grava o formulário na hora e acrescenta o método no `.py`. O undo desfaz só a ligação, avisa ou não alcança essa operação?
- Num campo de texto do Inspector, o Ctrl+Z desfaz a digitação ou a última operação do formulário?

**Pronto quando:** uma sequência de operações de todos os tipos, desfeita por inteiro, devolve o arquivo original byte a byte.

**Resultado:** ver `docs/desenvolvimento/specs/2026-12-25-undo-redo-design.md`. Desfazer um evento tira só a ligação e avisa que o método continua no `.py`. Num campo, o Ctrl+Z desfaz a digitação enquanto ela não foi aplicada.

## 5. Copy/paste e seleção múltipla

**Objetivo:** copiar, colar e agir em vários componentes de uma vez (RF-009, §7.2).

**Escopo:**
- Ctrl+C, Ctrl+X, Ctrl+V e Ctrl+D (duplicar), com os filhos junto e nomes novos sem conflito.
- Colar entre formulários do mesmo projeto.
- Seleção múltipla com Ctrl+clique e Shift+clique, na área de design e na árvore.
- Apagar, mover e copiar a seleção inteira.
- Envolver a seleção num container novo ("Wrap in Row").
- Menu de contexto na área de design e na árvore.

**Perguntas para o brainstorming:**
- Os eventos do componente copiado continuam ligados ao mesmo método ou ficam vazios?
- Com vários componentes selecionados, o Inspector edita as propriedades em comum ou só mostra quantos são?

**Pronto quando:** uma Row com botões é copiada para outro formulário, com nomes válidos, e cada operação é desfeita com um Ctrl+Z.

**Resultado:** ver `docs/desenvolvimento/specs/2026-12-25-copy-paste-design.md`. Os eventos continuam ligados no mesmo formulário e ficam vazios em outro. Com vários selecionados, o Inspector edita as propriedades em comum.

## 6. Designer pelo teclado

**Objetivo:** montar um formulário sem usar o mouse (RNF-011, §19.7).

**Escopo:**
- Andar pela área de design e pela árvore com as setas.
- Mover e reordenar o componente selecionado, e colocá-lo dentro ou fora de um container, como alternativa a arrastar.
- Adicionar um componente da paleta com Enter, no lugar da seleção.
- Expandir e recolher os containers da árvore (§7.5).
- Rótulos acessíveis nos controles do designer.

**O que já se sabe:** a área de design não recebe foco de propósito, para o Tab do Inspector não cair num controle que será refeito. Esta tarefa precisa rever isso com cuidado.

**Perguntas para o brainstorming:**
- O zoom e o alto contraste da interface (RNF-011) ficam para a 1.0, como hoje, ou entram aqui?

**Pronto quando:** o formulário do tutorial "Your first app" é montado só com o teclado.

**Resultado:** ver `docs/desenvolvimento/specs/2026-12-26-keyboard-designer-design.md`. A árvore recebe as teclas, e a área de design continua sem foco. Zoom e alto contraste da interface ficam para a 1.0.

## 7. Componentes simples

**Objetivo:** TextArea, CheckBox, Select e Image (RF-011).

**Escopo:** para cada componente:
- Registro, validação, componente tipado no runtime e desenho no modo de design.
- Eventos próprios, como `on_change`, com o valor novo.
- Tipo lista no registro e editor de lista no Inspector, para as opções do Select. A Table e o TabView vão usá-los depois.
- Ícone na paleta, e foco desligado na área de design (`_take_no_focus`).
- Tabela no guia.
- Image: arquivos de `src/assets`, escolhidos no Inspector, com o texto alternativo.

**Perguntas para o brainstorming:**
- TextArea é um componente próprio ou uma propriedade `multiline` do TextField?
- As opções do Select têm só texto ou também um valor?
- Radio, Switch e Slider aparecem na proposta de redesenho e estão fora da 1.0 (§21.4). Continuam fora?

**Pronto quando:** um formulário de cadastro com os quatro componentes funciona, e o código lê e muda os valores.

**Resultado:** TextArea, CheckBox, Select e Image na paleta, no Inspector e no runtime. O TextArea é um componente próprio, e as opções do Select são só texto. O Select usa o `DropdownM2` do Flet, melhor com o teclado que o `Dropdown`. O Inspector ganhou uma caixa para as opções e outra para escolher ou adicionar imagens, e o designer só abre imagens de `src/assets`. Um cadastro com os quatro foi montado no Studio real, com o código lendo e mudando os valores. Detalhes em `docs/desenvolvimento/specs/2026-12-26-simple-components-design.md`.

## 8. Componentes de layout

**Objetivo:** Grid, Stack, ScrollView e TabView (RF-011, §9), com inserção por arrastar.

**Escopo:**
- Registro, runtime e modo de design dos quatro, com o caminho escolhido na tarefa 1.
- Propriedades que dependem do container pai: colunas ocupadas (Grid) e posição (Stack).
- Troca das faixas de inserção por um indicador sobreposto, em todos os containers, inclusive Column e Row. O designer fica igual ao app.
- No Stack, o componente cai no ponto do mouse; no Grid, antes ou depois do filho apontado.
- TabView: criar, renomear, reordenar e apagar abas; no designer, clicar numa aba a mostra.
- Mover componentes entre os containers novos e os antigos.

**Decidido na tarefa 1:** Grid é `ResponsiveRow`, Stack é `Stack`, ScrollView é uma coluna ou linha com `scroll`, e TabView é `Tabs` com `TabBar` e conteúdo trocado, sem `TabBarView`. O filho do Grid escolhe quantas colunas ocupa. A spec da tarefa 1 traz o cálculo da posição do mouse.

**Perguntas para o brainstorming:**
- O ScrollView é um componente próprio ou basta o `scroll` que a Column já tem?
- No Grid, a largura do filho muda com o tamanho da janela (`xs`, `md`) já na 0.4?

**Pronto quando:** um formulário com abas, e uma grade dentro de uma delas, é montado só arrastando e aparece igual no app.

**Resultado:** Grid, Stack e TabView na paleta, no Inspector e no runtime. O ScrollView não existe: a Row ganhou o `scroll` da Column. Uma linha sobreposta mostra onde o componente entra, e o canvas tem os tamanhos do app: de seis layouts comparados, cinco deram imagens idênticas, e no sexto só a seta do Select difere. Um formulário com abas, uma grade numa e um Stack na outra foi montado só arrastando no Studio real. A largura por tamanho de janela (`xs`, `md`) ficou como pendência. Detalhes em `docs/desenvolvimento/specs/2026-12-26-layout-components-design.md`.

## 9. Table e Dialog

**Objetivo:** mostrar listas de dados e abrir diálogos (RF-011).

**Escopo:**
- **Table:** colunas definidas no designer, linhas preenchidas pelo código, seleção de linha com evento e rolagem com muitas linhas.
- **Dialog:** um formulário próprio, com os três arquivos, desenhado no designer, aberto e fechado pelo código, com o resultado devolvido a quem o abriu, em eventos `def` e `async def`.
- Mensagem e confirmação prontas, para o caso comum.
- Botão do Enter, botão do Esc e resultado do diálogo, como `Default`, `Cancel` e `ModalResult` no Delphi.

**Decidido na tarefa 1:** o Dialog é mostrado como `AlertDialog`. A Table é um `DataTable` com linhas sob demanda: 1 000 linhas levam cerca de 0,4 s e 5 000, cerca de 2 s. Paginação fica para depois. Navegar entre formulários comuns continua em aberto (§23.2).

**Perguntas para o brainstorming:**
- No `.pydeiform`, o diálogo é um tipo de raiz novo (`Dialog`) ou um `Form` com uma propriedade?
- Como o diálogo recebe dados de quem o abre e devolve o resultado?

**Pronto quando:** um cadastro lista registros numa tabela e edita um deles num diálogo, sem usar o Flet diretamente.

**Resultado:** Table no Inspector, no canvas e no runtime, e **File > New Dialog** cria um diálogo com OK e Cancel. O diálogo é um tipo de raiz novo; o código preenche os campos e lê o retorno de `show()` ou `await show_async()`. O Button ganhou `default`, `cancel` e `result`, e o runtime, `show_message` e `confirm`. A Table não usa o `DataTable`, porque o cabeçalho dele rola com as linhas. Um cadastro com os dois funcionou num app real, só com mouse e teclado. Detalhes em `docs/desenvolvimento/specs/2026-12-26-table-dialog-design.md`.

## 10. Canvas: aparência e navegação

**Objetivo:** a área de design mostra o formulário como ele vai ficar e deixa claro onde cada coisa está. A referência é `docs/desenvolvimento/propostas/2026-12-24-redesign/`.

**Escopo:**
- Moldura de janela em volta do formulário, no tamanho dele, sobre um fundo pontilhado.
- Limites visíveis dos containers. O indicador de inserção novo entra na tarefa 8.
- Etiqueta com o nome do componente selecionado, e alças que ajustam largura e altura quando o layout permite.
- Zoom de 25% a 400% e pan.
- Tema claro ou escuro para o app em desenho.
- Paleta e árvore com a mesma largura. A paleta já rola.

**Decidido na tarefa 1:** zoom e pan pelo `InteractiveViewer`; contorno, etiqueta e alças sobrepostos, com as alças dentro do componente; tema do app definido no `Container` do formulário.

**Fora do escopo:** snap to grid e guias de alinhamento, que dependem do container `Canvas` (depois da 1.0).

**Perguntas para o brainstorming:**
- O tema do canvas é só uma visualização no designer ou vira uma configuração do app?
- Fazer mockups antes, a partir da proposta?

**Pronto quando:** num formulário com containers aninhados, dá para ver onde cada componente começa e termina, e o arrasto continua certo em qualquer zoom.

**Resultado:** o formulário aparece numa janela desenhada, no tamanho dele, sobre um fundo pontilhado, com zoom de 25% a 400% e pan. O componente selecionado mostra o nome e até três alças, só nos eixos que o layout obedece; soltar uma alça é um passo de undo. O tema do canvas é só uma visualização, e não houve mockups. No Studio real, mover, soltar da paleta e redimensionar deram a posição certa (diferença de até 1 px) de 50% a 200%, e as alças também a 400%. O conteúdo de seis layouts foi comparado com o do app: só a seta do Select difere. Detalhes em `docs/desenvolvimento/specs/2026-12-26-canvas-look-design.md`.

## 11. Preview

**Objetivo:** testar o formulário em vários tamanhos de janela, sem as marcações do designer e sem executar o app (RF-010).

**Escopo:**
- Modo de preview na janela do designer, com o formulário desenhado pelo mesmo runtime.
- Tamanhos prontos e tamanho livre.
- Os componentes respondem (digitar, marcar, trocar de aba), mas o código do usuário não roda.
- Tema claro e escuro.

**Perguntas para o brainstorming:**
- O preview fica no lugar da área de design ou numa janela própria?

**Pronto quando:** o preview de um formulário responsivo em três tamanhos bate com o app executado nos mesmos tamanhos.

**Resultado:** o preview fica no lugar da área de design, com `Ctrl+P` ou um botão, e ocupa a janela inteira. O formulário é o do runtime, vivo, sem o código do usuário: digitar, marcar, trocar de aba e escolher uma linha funcionam. O tamanho vem de uma lista, de dois campos ou de alças, e não muda o formulário nem apaga o que foi digitado. Em três tamanhos, o layout foi o mesmo do app executado; a diferença de menos de 1% dos pixels vem da fração de pixel no tamanho da janela. Detalhes em `docs/desenvolvimento/specs/2026-12-26-preview-design.md`.

## 12. Eventos e métodos em sincronia

**Objetivo:** o formulário e o `.py` não ficam mais desencontrados (RF-013, RF-014).

**Escopo:**
- Renomear um componente ou um handler oferece renomear o método no `.py`.
- Desvincular um evento pelo Inspector.
- Escolher um método que já existe, em vez de criar outro.
- Avisar no Inspector quando o método não existe no código.
- Eventos novos: `on_close` do formulário, e `on_focus` e `on_blur` onde fizerem sentido (§10.1).

**O que já se sabe:** hoje o designer só acrescenta métodos ao `.py` e nunca muda outro byte. Renomear quebra essa regra, que é uma promessa do produto.

**Perguntas para o brainstorming:**
- Renomear só a linha do `def`, ou também as chamadas ao método? Pedir confirmação com o que vai mudar?
- O que fazer com um método que ficou sem evento: mostrar, ou deixar para o usuário?
- O `on_close` pode impedir o fechamento da janela (por exemplo, "salvar antes de sair?")?

**Pronto quando:** renomear um componente com evento mantém o app funcionando, e o `diff` do `.py` só mostra o nome trocado.

**Resultado:** renomear um componente ou um método mostra as linhas do `.py` que mudam e, com confirmação, troca só os nomes, na aba aberta ou no disco; undo e redo fazem o mesmo no sentido inverso. A aba Events tem um menu para escolher um método, criar, renomear e desvincular, e avisa quando o método não existe. `on_close` mantém a janela aberta com `return False`, e os campos ganharam `on_focus` e `on_blur`. No Studio real, com um emoji na linha e CRLF no arquivo, só os nomes mudaram. Usos em outros arquivos ficaram como pendência.

## 13. Renomear formulários

**Objetivo:** renomear um formulário pelo Studio, com os três arquivos e a classe (pendências da 0.1 e da 0.2).

**Escopo:**
- Renomear pelo Explorer e pelo campo `name` do Inspector.
- Renomear os três arquivos, a classe do usuário e o import do `_ui.py`.
- Atualizar o `main_form` do `pyproject.toml` e o import do `main.py`.
- Atualizar abas abertas, breakpoints e configurações de execução.
- Se uma etapa falhar, voltar ao estado anterior.
- Apagar um formulário pela metade: fechar o form no designer mesmo quando só parte dos arquivos foi para a Lixeira.

**Perguntas para o brainstorming:**
- Outros arquivos que importam o formulário: atualizar também, com confirmação, ou só listar?

**Pronto quando:** o formulário principal de um projeto é renomeado e o app abre em seguida, sem edição manual.

**Resultado:** o Explorer e o campo `name` do Inspector renomeiam o formulário, inclusive o principal, depois de mostrar as linhas de cada arquivo. Os três arquivos, as classes, os métodos de evento com o nome padrão, o `pyproject.toml` e os imports dos outros arquivos mudam juntos; se um não puder ser gravado, todos voltam. No Studio real, o formulário principal foi renomeado com uma aba não salva e um breakpoint, e o app abriu. Apagar pela metade fecha o formulário e diz o que sobrou. Imports ao renomear uma pasta ficaram como pendência.

## 14. Abrir projetos e modo de confiança

**Objetivo:** criar e abrir projetos por dentro do Studio, sem executar código de um projeto em que a pessoa ainda não confia (RF-001, RF-002, RF-003, §16.1).

**O que já se sabe:** hoje o projeto só vem pela linha de comando. Abrir um projeto já executa coisas dele: o `uv sync` e o Jedi, que roda o Python do `.venv` do projeto. A lista completa do que não pode rodar está no §16.1.

**Escopo:**
- Tela inicial com projetos recentes, New Project e Open Project.
- Assistente com nome, pasta e versão do Python, com o template "Desktop App".
- Pergunta de confiança ao abrir um projeto pela primeira vez, registrada por pasta, nas preferências do Studio.
- Modo restrito: ver e editar arquivos e formulários, sem Run, Debug, `uv sync` nem o Python do projeto no language server.
- Faixa visível no modo restrito, com o botão para confiar, e um jeito de revogar a confiança.
- Projetos criados no Studio já são confiáveis.

**Perguntas para o brainstorming:**
- Trocar de projeto na mesma janela ou abrir outro Studio?
- No modo restrito, o language server funciona sem o ambiente do projeto ou fica desligado?

**Pronto quando:** um teste abre um projeto com código malicioso no `.pth` e no `pyproject.toml`, sem confiar nele, e nada é executado.

**Decisões (2026-12-26):** a tarefa sai em dois PRs. O primeiro tem a tela inicial, o projeto em branco e a caixa Use Git; o segundo, o modo de confiança. Os projetos padrão e customizado viraram as tarefas 17 e 18. Outro projeto abre em outro Studio, e no modo restrito o language server fica desligado.

**Resultado do primeiro PR:** o Studio abre sem pasta, cria e abre projetos, e a janela do designer só aparece com um projeto.

**Resultado do segundo PR:** o Studio pergunta se a pessoa confia no projeto. No modo restrito, um projeto hostil com código no `.pth`, no `setup.py` de uma dependência e num `jedi.py` na raiz não executou nada; ao confiar nele, os três executaram. O Studio também deixou de usar a pasta de onde foi iniciado, que resolveu o aviso de `build/windows` da tarefa 15.

## 15. Busca, abas e janelas

**Objetivo:** resolver as pendências do editor e do Explorer marcadas para a 0.4.

**Escopo:**
- **Busca:** substituir em vários arquivos, com prévia; filtros de inclusão e exclusão; procurar também no texto não salvo das abas; atualizar os resultados depois de editar.
- **Sessão:** lembrar as abas abertas, e a posição e o tamanho das duas janelas; abrir maximizado sempre que for o caso.
- **Explorer:** ver mudanças feitas fora do Studio e arrastar arquivos para mover.
- **Abas:** a marca "(deleted)" que não sai quando o arquivo volta, e a prévia substituída antes de o editor avisar da digitação.

**Perguntas para o brainstorming:**
- É muita coisa para uma PR. Dividir em duas: busca, e sessão com Explorer?

**Pronto quando:** `docs/pendencias.md` não tem itens do editor e do Explorer marcados para a 0.4, ou os que sobraram foram remarcados com o motivo.

**Decisões (2026-12-26):** a tarefa sai em dois PRs: o primeiro é a busca; o segundo, a sessão, as janelas, o Explorer e as abas.

**Resultado do primeiro PR:** o painel de busca substitui um resultado, um arquivo ou tudo, com prévia; tem filtros de inclusão e exclusão, usa o texto não salvo das abas e se atualiza depois das edições.

**Resultado do segundo PR:** as abas e o lugar das duas janelas voltam na próxima sessão, e a principal abre maximizada sempre. O Explorer mostra o que outros programas mudaram e move arquivos, pastas e formulários por arrasto. Todas as pendências do editor e do Explorer marcadas para a 0.4 saíram da lista; a do foco dos componentes novos é um cuidado permanente e ficou sem versão.

## 16. Desempenho do designer e testes de interface

**Objetivo:** o designer continua rápido em formulários grandes, e a interface passa a ter alguma verificação automática.

**O que já se sabe:** a área de design é refeita por inteiro a cada operação, e a otimização foi deixada para a 0.4 (especificação §13, item 8). Na tarefa 1, refazer 200 componentes levou cerca de 160 ms e mudar um só, menos de 25 ms. Um arrasto simulado é cancelado se o cursor real estiver fora da janela.

**Escopo:**
- Medir a resposta ao arrastar com 200 componentes (RNF-003: 50 ms) e a abertura de um projeto com 20 formulários (RNF-002: 3 s).
- Refazer só o que mudou, se a medida pedir.
- Testes automatizados das duas metas.
- Verificar se o `flet test` roda no runner Windows do GitHub e, se rodar, criar um teste do designer e um da execução.
- Apps gerados não mais lentos que os mesmos em Flet (RNF-019), pedido pelo dono do projeto em 26/12/2026. Feito no primeiro PR da tarefa; o designer e os testes de interface ficam no segundo.

**Perguntas para o brainstorming:**
- Se a janela não abrir no GitHub, vale manter os testes de interface só na máquina de desenvolvimento, num roteiro do repositório?

**Pronto quando:** as duas metas são medidas por testes e atendidas, e há uma decisão registrada sobre os testes de interface.

**Resultado do primeiro PR:** um app gerado não é mais lento que o mesmo em Flet ao responder a eventos (RNF-019). A abertura com 200 componentes leva 0,1 s a mais, e encher uma tabela de 1.000 linhas, 0,07 s a mais.

**Resultado do segundo PR:** com 200 componentes, o arrasto trava o Studio por no máximo 16 ms (meta de 50 ms). Selecionar foi de cerca de 800 para 50 ms, e o travamento de vários segundos depois do clique acabou. Um projeto com 20 formulários abre em 2,6 s (meta de 3 s). Um job do CI abre as janelas reais, arrasta um componente e executa um app gerado.

## 17. Projeto padrão

**Objetivo:** a opção "Standard project" da tela New project cria um projeto Windows completo, pronto para trabalhar.

**O que já se sabe:** a tela e a opção existem desde a tarefa 14, com a opção desligada. O projeto em branco cria só o mínimo.

**Escopo:**
- Definir a estrutura de pastas e as bibliotecas padrão dos projetos Windows.
- Criar a estrutura e instalar as bibliotecas ao criar o projeto, mostrando o andamento.
- Ligar a opção "Standard project".

**Perguntas para o brainstorming:**
- Quais bibliotecas entram no padrão? Todas precisam de licença permissiva.
- O que acontece se a instalação falhar, por exemplo sem internet?

**Pronto quando:** um projeto padrão criado pelo Studio abre, roda e importa todas as bibliotecas padrão.

**Resultado:** o projeto traz as pastas `forms`, `components`, `db`, `services`, `reports`, `assets` e `tests`, dez bibliotecas e o banco já ligado, sem tabelas. Um teste cria o projeto, instala tudo e segue o README até gravar numa tabela nova, no Python 3.12 e no 3.14. O Console mostra a instalação linha por linha. Sem internet, o projeto abre, o erro aparece no Console e o Run tenta de novo.

## 18. Projeto customizado

**Objetivo:** a opção "Custom project" deixa a pessoa escolher quais das bibliotecas padrão entram no projeto.

**Escopo:**
- Lista das bibliotecas da tarefa 17, com uma descrição curta de cada uma, para marcar.
- Criar o projeto só com as escolhidas, pelo mesmo caminho do projeto padrão.

**Pronto quando:** o projeto criado tem as bibliotecas marcadas e nenhuma das outras.

**Resultado:** nove itens para marcar, numa lista rolável. O código pronto acompanha a escolha: sem Database, por exemplo, não há a pasta `db`. Um teste monta as 512 combinações e confere que nenhuma importa ou lista o que não foi marcado.

## 19. Configuração do projeto

**Objetivo:** definir os dados do aplicativo e as bibliotecas sem abrir o `pyproject.toml` nem um terminal. Entrou na 0.4 em 2026-12-27, a pedido do dono.

**Escopo:**
- Menu Project > Project Settings…, com as abas Application e Libraries.
- Ícone, nome, versão, descrição, empresa, copyright e formulário principal.
- A lista de bibliotecas do projeto customizado, com as do projeto já marcadas; salvar instala e remove.

**Pronto quando:** o aplicativo executado mostra o nome e o ícone escolhidos, e uma falha na instalação deixa o projeto como estava.

**Resultado:** nada muda antes do Save. O título do formulário principal acompanha o nome do aplicativo enquanto a pessoa não o trocar. O ícone vira `src/assets/icon.ico`, que o runtime usa e o `flet build` já procura. Trocar o formulário principal também muda as linhas do `src/main.py`, depois de confirmar. Marcar uma biblioteca só a instala: nenhum código é criado.

## 20. Campo de data

**Objetivo:** um componente para escolher uma data, como um vencimento, sem digitá-la num TextField. Entrou na 0.4 em 2026-12-27, a pedido do dono.

**Escopo:**
- Componente `DatePicker`: um campo para digitar a data, com um botão que abre o calendário.
- `value`, `min_date` e `max_date` são `datetime.date` no código e `AAAA-MM-DD` no `.pydeiform`.
- O formato e o idioma são os do Windows.

**Pronto quando:** um formulário com o campo é montado no designer, e o código lê e muda a data.

**Resultado:** dá para digitar com ou sem os separadores (`31122026`). Uma data inválida ou fora dos limites deixa o campo em vermelho, com `value` em `None` e `valid` em `False`. O Esc fecha só o calendário, e não o diálogo embaixo dele. O Inspector também tem o calendário. No caminho, foi corrigido um defeito dos outros campos: sem `label`, o `hint` só aparecia com o foco.

## 21. Campo de número e valor

**Objetivo:** digitar um valor em dinheiro, uma quantidade ou uma porcentagem sem converter texto no código. Entrou na 0.4 em 2026-12-27, a pedido do dono, com as tarefas 22 a 28: é o que falta para montar uma aplicação padrão do Windows, como a de contas a pagar e a receber.

**Escopo:**
- Componente de número, com `value` em `Decimal`.
- Casas decimais, prefixo (`R$`), sufixo (`%`), mínimo e máximo.
- Separadores do Windows, com erro no campo como no DatePicker.

**Pronto quando:** um valor digitado como `1.234,56` chega ao código como `Decimal("1234.56")`, e o contrário também.

**Resultado:** o componente `NumberField`. Um texto que poderia ser dois números, como `12.50` com vírgula decimal, vira erro no campo. O que o código atribui é arredondado para as casas do campo. O DatePicker e o NumberField agora têm uma base comum.

## 22. Máscara no TextField

**Objetivo:** digitar CPF, CNPJ, telefone e CEP com a pontuação colocada pelo campo.

**Escopo:**
- Propriedade `mask`: `0` é dígito, `L` é letra, `A` é um dos dois e `|` separa máscaras (CPF ou CNPJ).
- `value` sem a pontuação, `text` como na tela e `valid`.
- Máscaras prontas no Inspector.

**Pronto quando:** um campo com máscara só aceita o que cabe nela, e o código sabe se está completa.

**Resultado:** a pontuação aparece enquanto a pessoa digita. Ao corrigir no meio do texto, ela só se ajeita ao sair do campo, porque reescrever o texto levaria o cursor para o fim. O CNPJ alfanumérico entra. O dígito verificador fica por conta do código do aplicativo.

## 23. Select com valor e busca

**Objetivo:** escolher um fornecedor numa lista grande e ter no código o `id` dele, e não só o nome.

**Escopo:**
- `options` aceita no código um dicionário `{id: nome}`; `value` é o `id` e `text`, o nome.
- Propriedade `search`: uma janela de busca no lugar do menu.

**Pronto quando:** uma lista de 1 000 fornecedores do banco é filtrada digitando, e `value` é o `id` do escolhido.

**Resultado:** a busca ignora acentos e funciona também dentro de diálogos e no Preview. Aparecem até 100 opções por vez, então o tamanho da lista não pesa na tela. Com **Clear**, a pessoa pode voltar para nada escolhido.

## 24. Table: ordenar, formatar, colorir e selecionar várias

**Objetivo:** usar a Table como a lista de contas: ordenada pelo vencimento, com as vencidas em destaque.

**Escopo:**
- Clicar no cabeçalho ordena, pelo valor e não pelo texto.
- Formato de cada coluna: valor, data ou texto.
- Cor de uma linha definida pelo código.
- Seleção de várias linhas, como propriedade.
- Rolagem horizontal quando as colunas não cabem.
- Páginas, com `page_size`.

**Pronto quando:** uma lista de contas mostra valores e datas no formato do Windows, ordena por qualquer coluna, destaca as vencidas e dá baixa em várias de uma vez.

**Resultado:** ordenar e trocar de página não mudam `rows` nem o número das linhas para o código. A cor vale para o texto da linha, e a seleção de várias usa caixas de marcar. Uma lista de 5 000 contas, com páginas de 50, abre em 0,04 s.

## 25. Telas na mesma janela

**Objetivo:** dividir o aplicativo em vários formulários que se alternam na janela principal, em vez de um só com tudo dentro.

**Escopo:**
- Componente `FormView`, a área em que outro formulário aparece, posto pelo código ou escolhido no Inspector.
- Evento `on_show`, a cada vez que a tela aparece.
- Ao fechar a janela, as telas guardadas também podem impedir.
- Uma tela em cada aba.

**Pronto quando:** um aplicativo com três formulários passa de um para o outro sem abrir janelas, e cada um tem o próprio arquivo.

**Resultado:** a tela é um Form comum. Se o código guarda o objeto, ela volta como a pessoa deixou; se cria outro, começa do zero. Renomear um formulário muda também as áreas que o mostram, e o Preview mostra a tela escolhida.

## 26. Menu, barra de ferramentas e atalhos

**Objetivo:** dar ao aplicativo o menu principal, a barra de ferramentas, o menu de contexto e as teclas de atalho.

**Escopo:**
- Menu principal com submenus, separadores e atalhos, com um editor no designer.
- Barra de ferramentas com botões de ícone. O Button também ganha ícone.
- Menu de contexto, principalmente na Table.
- Atalhos como F2 e Ctrl+N. As teclas do runtime (Esc, Enter e as setas da Table) continuam funcionando.

**Decisões (2026-12-27):** cada item aponta para o mesmo método; a ação única do Delphi fica como pendência. O menu é um componente do formulário principal e continua no lugar quando a tela do FormView troca. O menu de contexto tem submenus.

**Pronto quando:** o mesmo método roda pelo menu, pela barra, pelo atalho e pelo menu de contexto.

**Resultado:** seis componentes na categoria Menus, `icon` e `shortcut` no Button e `context_menu` em onze componentes. Os itens entram pelo botão direito, e o Inspector tem uma janela de ícones e outra que lê as teclas. Na Table, o botão direito seleciona a linha antes de abrir o menu. O menu ainda não abre com Alt ou F10.

## 27. Escolher arquivos e pastas

**Objetivo:** abrir e salvar arquivos com as janelas do Windows: anexar um boleto, salvar um PDF.

**Escopo:** funções no runtime para abrir um ou vários arquivos, salvar e escolher uma pasta, em versões comum e `async`, no molde de `show_message`.

**Pronto quando:** o código recebe um `Path`, ou `None` se a pessoa cancelar, sem usar o Flet.

**Resultado:** `open_file`, `open_files`, `save_file` e `choose_folder`, com versões `_async`. A janela de salvar é a do próprio Windows: a do Flet esvaziava o arquivo existente antes de o aplicativo gravar o novo.

## 28. Componentes de apoio

**Objetivo:** completar a biblioteca com o que essas aplicações usam.

**Escopo:** grupo de Radio, barra de progresso, barra de status e gráfico de barras, linhas e pizza.

**Decidido em 2026-12-27:** o gráfico usa a biblioteca `flet-charts` (Apache 2.0). O cliente do Flet dos aplicativos já a traz, e um teste em janela real desenhou barras, linhas e pizza. A versão precisa ser a mesma do Flet (1.1.4). Descartados: `matplotlib` (soma cerca de 9 MB mais o `numpy`, e o gráfico vira uma imagem parada), `plotly` (precisa de um navegador) e `pygal` (LGPL).

- Ela entra só pelo Project Settings: não aparece no projeto padrão nem na lista do projeto customizado.

**Resultado:** `RadioGroup`, `ProgressBar`, `StatusBar` e `Chart` prontos no designer, no preview e no aplicativo, em dois PRs. O `Chart` está sempre na paleta e é desenhado com dados de exemplo; sem a biblioteca no projeto, o Studio avisa ao colocar um, e o aplicativo diz o que fazer. O cliente do Studio agora traz o `flet-charts`. Spec: `docs/desenvolvimento/specs/2026-12-27-support-components-design.md`.

**Pronto quando:** os quatro são montados no designer e funcionam num aplicativo.

## 28a. Explorer, abas e fim do depurador

Entrou na 0.4 em 2026-12-27: o dono criou o app de contas no Studio, seguindo o futuro tutorial, e anotou o que faltava.

**Resultado:** F2 renomeia no Explorer, o segundo clique vai para o texto, um arquivo novo abre pronto para digitar e as abas de mesmo nome mostram a pasta. O depurador termina com o app: antes, cada F5 deixava dois processos abertos até o Studio fechar. O painel lateral Database e um terminal no Studio ficam como pendências.

## 28b. Menu Database e testes

**Objetivo:** criar models e migrações e rodar os testes sem um terminal.

**Escopo:** New Model, Create Migration, Update Database, Undo Last Migration e Migration History, num menu que só aparece em projetos com a biblioteca Database; Run > Run Tests.

**Resultado:** o menu e o Run Tests funcionam com o Alembic e o pytest do projeto, e o README do projeto padrão ensina pelo menu. Spec: `docs/desenvolvimento/specs/2026-12-27-database-menu-design.md`.

## 28c. Cores no Console

**Objetivo:** distinguir erro, aviso e sucesso com um olhar.

**Escopo:** cores do pytest e do app do usuário, avisos e logs separados dos erros, resultado de cada execução e dos comandos do banco.

**Resultado:** o Console desenha as cores ANSI com as cores do tema, e Run Tests usa o formato curto do pytest, com links. Spec: `docs/desenvolvimento/specs/2026-12-28-console-colours-design.md`.

## 28d. Correções do tutorial: árvore, eventos e diálogos

**Objetivo:** corrigir o que faltou ao montar a janela principal e o login do app de contas.

**Escopo:** sinal de evento criado, marca de eventos na árvore, arrastar na árvore, cantos do Dialog, religar o evento ao renomear, opções no erro e na vírgula, `focus()`.

**Resultado:** criar um evento mostra uma mensagem e a aba Events, e a árvore marca eventos e métodos que faltam. A árvore aceita arrastar. O Dialog tem `border_radius`, e os campos têm `focus()`. Spec: `docs/desenvolvimento/specs/2026-12-28-tutorial-fixes-design.md`.

## 28e. Teclas de uma tabela que saiu da tela

**Objetivo:** corrigir o Enter que abria um registro de outra tela, achado na Parte 4 do tutorial.

**Resultado:** uma Table, ou um Select com busca, perde o foco quando sai da tela ou fica escondida. Antes, o Enter em um diálogo também abria a linha escolhida na tela anterior.

## 29. Guia: designer e componentes

**Objetivo:** ensinar o designer completo no guia do usuário, em inglês (§19.6).

**Escopo:**
- Página do Designer: undo, copiar e colar, teclado, zoom e preview.
- Componentes em páginas próprias, com imagem e um exemplo curto de cada um. As tabelas de propriedades continuam conferidas pelo registro.
- Como usar tabela e diálogo, com um exemplo completo.
- Projetos: criar, abrir e o modo restrito.
- Refazer as imagens que mudaram, com o roteiro no repositório, para as próximas versões.

**Pronto quando:** `mkdocs build --strict` passa, e o exemplo da tabela com diálogo funciona seguindo só o texto.

## 30. Aceitação e release 0.4.0

**Objetivo:** verificar a versão inteira e publicá-la no `main` pela release do git flow.

**Escopo:**
- Critérios de aceitação da 0.4, escritos no começo desta tarefa a partir dos requisitos da tabela acima.
- Repetir os critérios da 0.2 e da 0.3 que a 0.4 pode ter quebrado: código manual preservado, execução e depuração.
- Os projetos de `examples/` abrem e rodam sem mudança nos arquivos.
- Montar, usando apenas o PyDEI, um cadastro de contatos com SQLite. É a aplicação do critério de lançamento da 1.0 (§21.9), sem a parte do instalador.
- Montar também um controle de contas a pagar e a receber, com o que entrou nas tarefas 20 a 28.
- Relatório `docs/desenvolvimento/aceitacao-0.4.md`.
- Suíte completa em Python 3.12 e 3.14, cobertura e ruff.
- Versão `0.4.0` nos `pyproject.toml` dos pacotes, no `pyproject.toml.in` do cliente, no About, nas novidades da tela inicial (`WHATS_NEW`) e no `README.md`.
- Release, depois do merge da PR e do ok do dono:

```bash
git flow release start 0.4.0
git flow release finish 0.4.0      # faz o merge em main e develop e cria a tag
git push origin main develop 0.4.0
```

- GitHub Release com as novidades em inglês, e conferência do site publicado.

**Pronto quando:** a tag `0.4.0` está no `main`, e o relatório de aceitação mostra todos os critérios atendidos.

---

## Fora da versão 0.4

| Item | Versão |
|---|---|
| CLI, build de instalador e Python embutido no Studio | 0.5 |
| Zoom da interface, alto contraste e memória do Studio (RNF-007, RNF-011) | 1.0 |
| Data Binding | 1.1 |
| Container `Canvas`, snap to grid e guias de alinhamento | Pós-1.0 |
| DataGrid (edição na célula), TreeView, Switch, Slider e os demais componentes da §8.1 | Pós-1.0, conforme a necessidade |
| Plugins e SDK público | Pós-1.0 |
| Breakpoints condicionais, watch e alterar variáveis | Pós-1.0 |
| Integração com Git | Pós-1.0 |
