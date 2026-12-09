# Explorador de arquivos e Studio em duas janelas: design

Tarefa 5 de `TAREFAS02.md`. Requisito: §3.1 ("gerenciar arquivos"). Prepara as tarefas 6 (editor com abas) e 8 (integração entre designer e editor).

## Intenção

Hoje o Studio tem uma janela só, com o designer no centro, e o único jeito de abrir algo é o menu "Open Form". A partir da 0.2 o PyDEI é usado para criar apps de teste, que têm módulos além dos formulários (`models/`, `services/`). É preciso ver e gerenciar os arquivos do projeto dentro do Studio.

O dono do projeto decidiu o formato final do Studio: **duas janelas abertas ao mesmo tempo**.

- **Janela principal (código):** menu no topo, barra de atividades à esquerda (como a do VS Code), Explorer, área central do editor e console embaixo.
- **Janela do designer:** paleta, área de design, árvore de componentes e Inspector.

Na tarefa 8, as duas janelas se acompanham: ativar a aba de código de um form carrega o form no designer, e abrir ou selecionar um form no designer ativa a aba do código dele. A tarefa 5 não faz essa sincronização, mas separa as janelas e deixa o estado compartilhado pronto para ela.

## Objetivos

- Separar o Studio em duas janelas, no mesmo processo Python, compartilhando o `StudioState`.
- Janela principal com menu, barra de atividades, Explorer, área central e console.
- Janela do designer com o layout atual (paleta, árvore, área de design, Inspector).
- Explorer com a árvore de pastas e arquivos do projeto:
  - `.pydeiform` abre no designer;
  - `.py` e outros arquivos de texto abrem na área central, somente leitura, até a tarefa 6;
  - criar arquivo e pasta, renomear e apagar (para a Lixeira, com confirmação);
  - `.venv`, `__pycache__`, `.git` e o que estiver no `.gitignore` da raiz ficam ocultos;
  - `_ui.py` aparece marcado como gerado.
- Registrar a pergunta sobre apps PyDEI com várias janelas (requisitos §23.2 e `docs/pendencias.md`).

## Fora do escopo

- Abas, edição e salvamento de código (tarefa 6). Busca (tarefa 7).
- Sincronização entre a aba ativa e o form do designer (tarefa 8).
- Renomear formulários (continua pendente para a 0.4).
- Integração com o Git.
- Vigiar o disco para mudanças feitas fora do Studio (a tarefa 6 detecta mudança no arquivo aberto).
- Arrastar arquivos no Explorer para mover.
- Lembrar a posição e o tamanho das janelas entre sessões.
- Menu Edit: entra quando houver o que editar (tarefa 6).
- Ícones na barra de atividades além do Explorer.

## Antiobjetivos

- Perder código do usuário: apagar vai para a Lixeira e pede confirmação; nada é sobrescrito ao criar ou renomear.
- Quebrar o projeto por engano pelo Explorer: os arquivos de que o projeto depende para rodar ficam protegidos (ver "Arquivos protegidos").
- Lógica de arquivos dentro da interface: tudo que decide o que listar, ocultar, proteger, criar, renomear e apagar fica no `pydei.designer`, sem Flet e com 100% de cobertura.
- Uma janela travar a outra por trabalho pesado no loop: listar o projeto e ler arquivos são operações rápidas; nada de I/O longo no loop do Flet.

## Abordagens consideradas

O Flet 1.1.4 não tem API para abrir uma segunda janela a partir do Python. O `MultiView` existe, mas serve para quem embute o Flet em outro app.

1. **Dois apps Flet no mesmo processo (escolhida).** `ft.run_async` é chamado duas vezes no mesmo loop asyncio. Cada chamada abre o seu servidor e o seu cliente compilado (uma janela cada). As duas páginas vivem no mesmo processo e compartilham objetos Python. Um spike (2026-12-09) confirmou: as duas janelas abriram no mesmo PID, e cada uma atualizou um controle da outra com `page.update()`. Custo: dois processos Flutter (~100 MB a mais) e, se o loop travar, as duas janelas travam.
2. **Dois processos com socket local.** Isola as janelas, mas obriga a manter dois estados em sincronia e um protocolo de mensagens, e torna o caso de edições concorrentes da tarefa 8 bem mais difícil. Rejeitada: o isolamento não compensa num IDE pessoal.
3. **Uma janela com painéis destacáveis.** Impossível no Flet: um painel não sai da janela.

## Design

### Janelas

`studio_main(project_path)` passa a orquestrar as duas janelas:

```python
await asyncio.gather(ft.run_async(main_window), ft.run_async(designer_window))
```

- A janela principal abre primeiro e faz o que `studio_main` faz hoje antes do layout: carregar ou criar o projeto, mostrar os erros de ambiente e preparar o `.venv`. Se o projeto não abrir, as duas terminam.
- A janela do designer espera o projeto carregado (um `asyncio.Event`) antes de montar o layout. Se o projeto não abrir, ela fecha sem aparecer. *(Decisão de implementação: se o cliente permitir, a janela do designer pode abrir oculta, `AppView.FLET_APP_HIDDEN`, e aparecer quando o projeto estiver pronto.)*
- `StudioState`, `AppRunner` e o projeto são criados uma vez e compartilhados. Cada janela registra os seus próprios *listeners* no `StudioState`.
- **Fechar o designer** só esconde a janela (`prevent_close` + `window.visible = False`). View → Designer mostra de novo e traz para a frente.
- **Fechar a principal** fecha o Studio: pergunta sobre alterações não salvas (`can_discard`), encerra o sync e o app como hoje, e destrói as duas janelas. Os dois `run_async` retornam e o processo termina.
- Ctrl+S salva nas duas janelas. Delete apaga o componente selecionado só na janela do designer.
- Títulos: principal `PyDEI Studio — <projeto>`; designer `PyDEI Designer — <form>` com `*` quando há alterações não salvas.
- Posição: a principal abre maximizada; o designer abre com o tamanho padrão.
- Ao abrir o projeto, o designer carrega o form principal, como hoje.
- Diálogos (confirmações, erros, nomes) aparecem na janela onde a ação começou.

### Janela principal

```text
┌─ PyDEI Studio — hello ──────────────────────────────────────┐
│ File  Run  View  Help                                       │
│ [▶ Run] [■ Stop] [⟳ Restart]  ● Running                     │
├──┬───────────────┬──────────────────────────────────────────┤
│📁│ EXPLORER  + ▢ ⟳│ main_window.py — read only               │
│  │ ▾ src         │                                          │
│  │   ▾ forms     │   (Monaco somente leitura)               │
│  │     main_window.pydeiform                                │
│  │     main_window.py                                       │
│  │     main_window_ui.py  generated                         │
│  │   main.py     │                                          │
│  │ pyproject.toml│                                          │
├──┴───────────────┴──────────────────────────────────────────┤
│ Console                                                     │
└─────────────────────────────────────────────────────────────┘
```

- **Menu** (`ft.MenuBar`):
  - File: New Form, New File, New Folder, Save, Exit.
  - Run: Run, Stop, Restart.
  - View: Explorer, Designer, Console.
  - Help: About (diálogo com nome e versão do Studio).
- **Barra de ferramentas:** Run, Stop, Restart e as indicações de "em execução" e "preparando ambiente", como hoje. O menu "Open Form" sai: o Explorer o substitui.
- **Barra de atividades:** uma coluna estreita com o ícone do Explorer. Clicar mostra ou esconde o painel do Explorer, como no VS Code.
- **Área central:** um único `CodeEditor` (Monaco) com `read_only=True` e um cabeçalho com o caminho relativo e "read only". Antes de abrir algum arquivo, mostra uma mensagem curta. A tarefa 6 troca essa área pelas abas.
- **Console:** o `BottomPanel` atual, sem mudanças.

### Janela do designer

O layout atual (paleta e árvore à esquerda, área de design no centro, Inspector à direita), sem a barra de ferramentas. Sem form aberto, a área de design mostra "Open a form from the Explorer".

### Explorer

**Árvore.** O cabeçalho do painel mostra o nome do projeto, e a árvore começa nos itens da raiz. Pastas primeiro, depois arquivos, em ordem alfabética sem diferenciar maiúsculas. Pastas abrem e fecham com um clique, e o estado aberto/fechado se mantém quando a árvore é reconstruída. Ao abrir o projeto, `src` e `src/forms` já vêm abertos. A árvore é montada como a árvore de componentes (`tree.py`): uma linha por item, com recuo por nível.

**Abrir.** Clique duplo, ou Enter, num arquivo:
- `.pydeiform`: `can_discard()`, `state.open_form(path)`, mostra a janela do designer e a traz para a frente.
- Outro arquivo: lê o texto e mostra na área central. Se o arquivo não puder ser lido, não for UTF-8 ou passar de 1 MB, mostra "Cannot display this file" no lugar do editor.
- A linguagem do Monaco segue a extensão: `.py` → `python`, `.toml`, `.json`, `.md`, `.yaml`/`.yml` com a linguagem correspondente; o resto `plaintext`. O `CodeEditor` ganha a propriedade `language`.

**Marca de gerado.** `x_ui.py` com um `x.pydeiform` ao lado aparece em cinza, com o rótulo "generated".

**Ações.**
- Cabeçalho do Explorer: New File, New Folder, Refresh. O item é criado na pasta selecionada (ou na pasta do arquivo selecionado, ou na raiz).
- Cada linha tem um menu (botão "⋯" e clique direito): Rename, Delete, e, nas pastas, New File e New Folder.
- **Criar:** pede o nome. Recusa nome vazio, com `/` ou `\`, com caracteres inválidos no Windows, nomes reservados do Windows (`CON`, `NUL` etc.), nome já existente e a extensão `.pydeiform` ("use File → New Form"). O arquivo nasce vazio e fica selecionado; a pasta onde ele nasceu é aberta.
- **Renomear:** mesmas regras de nome. Se o item for parte de um formulário (o `.pydeiform`, o `.py` ou o `_ui.py` com o mesmo nome base), recusa com "Renaming forms comes in 0.4".
- **Apagar:** confirmação. Num item de formulário, a confirmação lista os três arquivos (os que existem) e apaga os três. Numa pasta, a confirmação diz quantos arquivos ela contém. Tudo vai para a Lixeira.
- **Arquivos protegidos:** não podem ser renomeados nem apagados: `pyproject.toml`, `src/main.py`, os arquivos do form principal (`[tool.pydei].main_form`) e qualquer pasta que contenha um deles. A mensagem explica o motivo.
- **Form aberto:** se a operação atinge o form aberto no designer (apagar o form ou renomear uma pasta que o contém), a regra é:
  - apagar: o designer fecha o form (`state.close_form()`, um método novo), descartando o que não foi salvo; a confirmação de apagar já avisa;
  - renomear a pasta: com alterações não salvas, recusa ("Save the form first"); sem elas, o `state.form_path` passa para o novo caminho.
- Depois de qualquer operação, e depois de New Form e Save (que gravam arquivos), a árvore é recarregada. O botão Refresh recarrega a árvore manualmente.

**Ocultos.** Sempre: `.venv`, `__pycache__`, `.git`. Depois, os padrões do `.gitignore` da raiz do projeto, num subconjunto do formato do Git:
- linhas vazias e comentários (`#`) são ignorados;
- `!` nega um padrão anterior;
- `/` no começo ancora o padrão na raiz; `/` no fim vale só para pastas;
- padrão sem `/` no meio vale em qualquer nível;
- `*`, `?` e `**`.

Arquivos `.gitignore` em subpastas não são lidos. A biblioteca usual para isso (`pathspec`) tem licença MPL-2.0, fora da lista de licenças permissivas; por isso o subconjunto é próprio.

### Pacotes e módulos

| Módulo | Conteúdo |
|---|---|
| `pydei.designer.files` (novo) | sem Flet, 100% de cobertura: listar a árvore do projeto já filtrada e ordenada; regras de ocultação (`.gitignore`); classificar um item (formulário, gerado, protegido); validar nomes; criar, renomear e apagar (com o conjunto de arquivos atingidos, para a confirmação). |
| `pydei.editor.control` | propriedade `language` no `CodeEditor` (Python e JavaScript da ponte). |
| `pydei.studio.state` | `close_form()`; ajuste do `form_path` quando a pasta é renomeada. |
| `pydei.studio.explorer` (novo) | o painel do Explorer. |
| `pydei.studio.main_window` (novo) | menu, barra de ferramentas, barra de atividades, área central, console. |
| `pydei.studio.designer_window` (novo) | o layout atual do designer. |
| `pydei.studio.window` | orquestra as duas janelas e o estado compartilhado. |
| `pydei.studio.strings` | os textos novos. |

**Lixeira:** `send2trash` (BSD-3-Clause, Python puro), dependência nova do `pydei-designer`. *(Decisão de implementação: o `pydei.designer` recebe a função de apagar por parâmetro, com `send2trash` como padrão, para os testes não dependerem da Lixeira.)*

### Testes

- `pydei.designer.files`: listagem, ordenação, padrões do `.gitignore` (cada regra do subconjunto, inclusive negação e âncora), classificação, validação de nomes, criar/renomear/apagar, form como conjunto de três arquivos, arquivos protegidos. 100% de linhas e ramos.
- `StudioState`: `close_form` e o ajuste do caminho na renomeação de pasta.
- `CodeEditor.language`: o valor chega à ponte (teste do controle, como os da tarefa 4.1).
- As janelas não têm teste automatizado (pendência "Testes de interface com `flet test`"). Verificação manual no `examples/hello`, registrada no fechamento.

## Registros desta tarefa

- **Requisitos §23.2:** apps PyDEI com mais de um formulário em janelas separadas. O Flet não abre uma segunda janela; o caminho usado no Studio (vários `run_async` no mesmo processo) também serve para os apps, com custos (um processo Flutter por janela, sem janela dona nem modal entre janelas). Decidir quando o runtime ganhar navegação entre formulários, com o que o Studio ensinar.
- **`docs/pendencias.md`:** o mesmo item, e as limitações que ficarem desta tarefa.
- **No fechamento:** a decisão das duas janelas vai para os requisitos (§23.1) e para a especificação (§8.2 e §13).

## Pronto quando

- `uv run pydei-studio examples/hello` abre as duas janelas.
- O Explorer mostra o projeto sem `.venv`, `__pycache__` e `uv.lock` (que está no `.gitignore`), e com o `_ui.py` marcado como gerado.
- Abrir o `.pydeiform` carrega o form no designer e traz a janela para a frente; abrir `main.py`, `pyproject.toml` e `README.md` mostra o texto somente leitura, com a linguagem certa.
- Criar, renomear e apagar arquivos e pastas funcionam; apagar um form apaga os três arquivos; os protegidos recusam.
- Fechar o designer esconde a janela, e View → Designer a traz de volta; fechar a principal fecha tudo.
- Cobertura de 100% em `pydei.designer`, ruff e testes verdes no 3.12 e no 3.14.
