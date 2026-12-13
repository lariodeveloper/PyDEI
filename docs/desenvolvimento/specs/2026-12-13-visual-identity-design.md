# Identidade visual do Studio: design

Tarefa 8.1 de `TAREFAS02.md`. Branch `feature/visual-identity`.

## Intenção

O Studio usa hoje o tema padrão do Flet (Material), com os ícones padrão do Material e sem logo, e parece um protótipo. O usuário quer uma aparência de IDE profissional. A referência é o VS Code, "pelo visual limpo e organizado". O PyDEI deve ter identidade própria e não copiar nenhuma IDE.

## Decisões do usuário (tomadas com maquetes no navegador)

- **Direção C, "Python blue and gold":** o layout limpo do VS Code (uma superfície plana, divisórias finas e destaque só no que está ativo), sobre um azul-ardósia escuro, com destaque dourado e barra de status azul. As cores vêm do azul e do amarelo do Python, sem usar a forma do logo do Python, que é marca registrada da PSF.
- **Logo "dois cantos e um componente":** um canto azul (em cima, à esquerda) e um dourado (embaixo, à direita) emolduram um quadrado claro, como a seleção de um componente no designer.
- **Ícones da barra lateral desenhados para o PyDEI** (aprovados): Explorer, Search e Designer (novo; traz a janela do designer para frente).
- **Abordagem A:** um módulo de tema próprio com as cores do C, aplicado às duas janelas, e ícones e logo em SVG dentro do pacote.

## Pesquisa de referência

- **VS Code:** a referência do usuário. Uma superfície só, a barra de atividades à esquerda, abas com a ativa marcada e a barra de status embaixo.
- **JetBrains:** o tema "Islands", padrão desde a versão 2025.3, separa as áreas em blocos arredondados. Foi a direção B, recusada.
- **Zed:** minimalista de propósito, com pouca cor e o código em destaque. Confirma a regra de usar a cor de destaque com moderação.
- **Delphi:** tem tema escuro na IDE, mas **não aplica o tema ao form em desenho**, para que ele apareça como vai rodar. O PyDEI faz o mesmo.

## Objetivos

- **Tema do Studio, escuro e claro, nas duas janelas:**
  - fundo, painéis, menus, abas, botões, campos, listas e diálogos;
  - a seleção no Explorer e na árvore;
  - o Inspector e a paleta.
- **Editor de código:** um tema do Monaco (`pydei-dark` e `pydei-light`) com as mesmas cores (fundo do editor, seleção, número de linha), definido em `index.html`. As palavras-chave vêm em dourado no escuro.
- **Barra de atividades:**
  - ícones próprios em SVG: Explorer, Search e Designer;
  - o ativo fica na cor do texto, com uma barrinha dourada à esquerda; os inativos ficam em cinza-azulado;
  - tooltip em cada ícone.
- **Botão Run** em dourado com texto escuro, como na maquete. Stop e Restart ficam discretos.
- **Barra de status azul** embaixo da janela principal: nome do projeto e estado da execução. Ela substitui o "Running" verde da barra de ferramentas.
- **Logo:**
  - SVG no pacote;
  - ícone da janela (`.ico`) nas duas janelas;
  - na caixa "About";
  - no menu, à esquerda de "File", com o nome PyDEI.
- **Menu View > Theme**, com as opções Dark, Light e System. O padrão é System, como hoje.
  - A escolha vale para as duas janelas e para o editor.
  - Ela fica gravada entre sessões com o `SharedPreferences` do Flet. Se ele não funcionar no cliente compilado, registra-se a pendência e a escolha vale só na sessão.
- **Área de design:** **não** recebe o tema do Studio. Ela mostra o app com o tema padrão do runtime, como ele vai rodar, como no Delphi.
- **Ícone do `.exe`:** o script `build_client.py` passa a logo para o `flet build`. Como ela só aparece depois de recompilar o cliente, isso pode ficar sem verificação.

## Valores do tema (tokens)

| Token | Escuro | Claro | Uso |
|---|---|---|---|
| `canvas` | `#17202b` | `#f5f7fa` | fundo das janelas, Explorer, painéis |
| `chrome` | `#121a23` | `#e9eef4` | menu, barra de atividades |
| `editor` | `#1b2531` | `#ffffff` | fundo do editor e da aba ativa |
| `border` | `#22303e` | `#dde3ea` | divisórias finas |
| `text` | `#dbe3ec` | `#1b2531` | texto |
| `muted` | `#7f8fa1` | `#6b7a8c` | texto secundário, ícones inativos |
| `selection` | `#26405a` | `#d6e4f3` | item selecionado em listas |
| `accent` | `#f2b84b` | `#e0a12e` | botão Run, barra do ícone ativo, aba ativa |
| `on_accent` | `#1b2531` | `#1b2531` | texto sobre o dourado |
| `status` | `#2f6fb0` | `#2f6fb0` | barra de status |
| `blue` | `#4d8fd3` | `#2e6eae` | links, foco, texto em `primary` (botões de texto, abas); clareado/escurecido na revisão final para 4,5:1 sobre canvas, chrome e editor. A logo mantém `#3f86cf` / `#2f6fb0` |

- **Contraste:** no tema claro, o dourado não passa no contraste mínimo de texto sobre fundo claro. Nele, o dourado aparece só em barras e preenchimentos, nunca como cor de texto.
- **Fontes:** Segoe UI na interface (nativa do Windows, a mesma do VS Code). No código e no console, Cascadia Code com Consolas como alternativa. Nenhuma fonte é empacotada.

## Fora do escopo

- **Alto contraste:** o tema de alto contraste dos requisitos fica para depois.
- **Temas do usuário:** não há temas personalizados nem editor de cores.
- **Ícones de arquivos no Explorer** (por tipo de arquivo) e ícones da paleta de componentes.
- **Reorganizar o layout:** os painéis continuam nos mesmos lugares.
- **Instalador e site:** o ícone e a logo deles vêm junto com o empacotamento.

## Antiobjetivos

- O Studio parecer um app Material genérico (botões gordos, cores geradas) em vez de uma IDE.
- Uma cópia reconhecível do VS Code, da JetBrains ou do logo do Python.
- O form em desenho mudar de aparência por causa do tema do Studio.
- Uma cor ou um tamanho de fonte espalhado pelo código, fora do módulo de tema.
- Texto ilegível (contraste abaixo de 4.5:1) em qualquer dos dois temas.

## Abordagens consideradas

- **Módulo de tema próprio e ícones em SVG (escolhida).** Controle total, sem dependência nova. Custa conferir cada tipo de controle.
- **Paleta gerada pelo Flet a partir de uma cor:** pouco código, mas fica com cara de Material, e o dourado não tem lugar garantido.
- **Ícones como fonte própria (TTF):** exige gerar a fonte com uma ferramenta extra a cada ícone novo; não compensa para três ícones.

## Design

- **`pydei/studio/theme.py`** (sem estado global além da escolha atual):
  - os tokens acima, como dois objetos imutáveis;
  - `build_theme(tokens) -> ft.Theme`, com `color_scheme` e os temas dos controles usados (menu, abas, botões, campos, diálogos, tooltip, scrollbar e divisória), `visual_density` compacta e `font_family`;
  - a função que aplica o modo às duas páginas e ao editor.
- **`pydei/studio/assets/`:** `logo.svg`, `logo.ico` (16, 32, 48 e 256 px), `logo.png` (256 px, para o `flet build`) e `icons/explorer.svg`, `icons/search.svg`, `icons/designer.svg`.
  - Os SVGs são desenhados à mão, numa grade de 24 px, com traço de 1.6 px e pontas arredondadas, como na maquete.
  - O `.ico` e o `.png` são gerados por um script de desenvolvimento (`scripts/build_logo.py`), que desenha a logo a partir das mesmas formas, e ficam no repositório. Se o script usar o Pillow (licença HPND, permissiva), ele entra só como dependência de desenvolvimento.
- **Ícones na tela:** `ft.Image(src=<svg>, color=<token>)` dentro do botão da barra de atividades. Se o Flet não pintar o SVG, cada ícone ganha uma variante por cor.
- **Strings novas em `strings.py`:** `theme`, `theme_dark`, `theme_light`, `theme_system`, `designer` (já existe) e `status_running`.
- **Testes, sem janela:**
  - os tokens têm contraste ≥ 4.5:1 entre texto e fundo e ≥ 3:1 nos textos secundários (cálculo WCAG simples no teste);
  - `build_theme` devolve um tema com as cores dos tokens;
  - os arquivos de ícones e da logo existem e são SVG válidos;
  - nenhum módulo do Studio, fora do `theme.py`, usa uma cor hexadecimal ou um `ft.Colors.*` (um teste varre o código).
- **Verificação visual:** capturas de tela das duas janelas nos dois temas, rodando o Studio no hello, revisadas antes de fechar.

## Deixado para quem constrói

- Os temas exatos de cada controle do Flet, desde que usem só os tokens.
- Como mostrar a barra de status (um `Container` no fim da página).
- Os detalhes do tema do Monaco (cores de tokens de sintaxe), dentro da paleta.
