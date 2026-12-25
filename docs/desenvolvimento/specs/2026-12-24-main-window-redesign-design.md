# Redesenho da janela principal (tarefa 13.2)

Tarefa 13.2 de `TAREFAS02.md`. Proposta: `propostas/2026-12-24-redesign/explorer.png`. Desenho aprovado pelo usuário em 24/12/2026.

## Intenção

Mostrar mais informação por tela, dizer com ícones o que cada arquivo é e pôr as ações onde o mouse está, sem perder a identidade azul e dourada do Studio.

## Decisões do usuário

- Só entra na 0.2 o que já tem base. Debug, Git e o resto da proposta estão em `docs/pendencias.md`.
- **Configuração de execução:** escolher só o arquivo a rodar (opção A). Configurações com nome, argumentos e variáveis foram recusadas por agora.
- Ficam fora: barra de título própria, menus Project e Tools e aba Terminal.

## Desenho

### Explorer

- **Linhas de 26 px**, com linhas de indentação e uma seta em pastas e forms.
- **Cabeçalho único:** "EXPLORER" e os botões de novo arquivo, nova pasta e atualizar. O nome do projeto continua na barra de status e no título.
- **Ícones por tipo:** Python, form, imagem, configuração, texto e outros. Arquivos gerados ficam apagados.
- **`_ui.py` abaixo do `.pydeiform`**, recolhido por padrão. A seta abre; clicar no nome do form continua abrindo o designer. O `list_tree` não muda, porque a busca também o usa.
- **Menu no botão direito**, e o mesmo menu no "⋯", que só aparece com o mouse em cima (some por opacidade, então continua alcançável pelo teclado).
- **"●"** nos arquivos com alterações não salvas, inclusive o form aberto no designer.
- **Sincronização:** trocar de aba seleciona o arquivo, abre as pastas acima dele e rola até ele. Um arquivo de biblioteca não muda a seleção.

### Barra de ferramentas

- **Run** menor (28 px), com Stop e Restart como ícones.
- **Arquivo a rodar:** `src/main.py` e os outros `.py` do projeto, sem gerados, `__init__.py` nem o `.py` dos forms, que só define a classe. A escolha vale para a sessão; se o arquivo sumir, volta para o `src/main.py`.
- **Python:** as versões 3.12 ou mais novas instaladas que o `uv` encontra. Trocar pede confirmação, para o app, grava `python` em `[tool.pydei]` sem tocar no resto do arquivo e recria o `.venv`.
- **Atalhos:** F5 (Run), Shift+F5 (Stop) e Ctrl+Shift+F5 (Restart), no editor e fora dele, mostrados nas dicas.

### Painel inferior

- Começa recolhido; abre no Run e quando o preparo do ambiente falha, como já fazia.
- A borda de cima arrasta para mudar a altura, entre 80 px e 70% da janela. A altura fica salva entre sessões (`pydei.panel_height`).

## Abordagens

- **Reaproveitar os controles do Flet (escolhida):** `ContextMenu`, `PopupMenuButton`, `GestureDetector` e uma `ListView` de linhas fixas. Sem dependência nem recompilar o cliente.
- **Árvore em HTML num WebView:** daria mais controle visual, mas criaria uma segunda ponte como a do Monaco e outro WebView na memória.
- **Agrupar o `_ui.py` no `list_tree`:** a busca no projeto usa a mesma função e deixaria de ver os arquivos agrupados.

## Testes

- Explorer: agrupamento, setas, ícones, marca de alteração, sincronização e lista de arquivos para rodar.
- `set_project_python`: insere, troca e preserva o resto do arquivo.
- `installed_pythons`: filtra e ordena; sem `uv`, lista vazia.
- Painel: começa recolhido, limites da altura e altura mantida ao recolher.
- Studio completo num projeto temporário, com imagens dos dois temas.
