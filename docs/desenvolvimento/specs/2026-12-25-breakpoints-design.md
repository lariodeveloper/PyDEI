# Breakpoints no editor

Tarefa 3 do `TAREFAS03.md`. Requisito: RF-018. Data: 2026-12-25. Situação: aprovada.

## Objetivo

Marcar e desmarcar breakpoints na margem do editor. As marcas acompanham as edições e continuam lá ao reabrir o arquivo e o Studio. O debugger passa a usá-las na tarefa 4.

## Abordagens

- **A (escolhida): o Monaco acompanha as marcas.** Cada breakpoint é uma *decoration* do modelo. O Monaco a move quando o texto muda, e a página avisa o Studio das linhas novas.
- **B: o Studio calcula as linhas a cada edição.** Refaz em Python o que o Monaco já faz, com mais código e mais chance de erro.

## Comportamento

- **Marcar e desmarcar:** clique na margem, F9 na linha do cursor ou Run > Toggle Breakpoint. Run > Remove All Breakpoints limpa o projeto inteiro.
- **Aparência:** bolinha vermelha, com um tom em cada tema, esmaecida ao passar o mouse na margem.
- **Onde vale:** arquivos Python do projeto, inclusive o `_ui.py` e os abertos somente para leitura. Bibliotecas não têm a margem, porque o debugger não para nelas.
- **Linha de `def` ou `class`** (decoradores incluídos): o breakpoint vai para a primeira instrução do corpo, depois da docstring. No `def`, o app pararia ao importar o arquivo. Marcar de novo o mesmo `def` desmarca. Com erro de sintaxe no arquivo, a marca fica onde foi pedida.
- **Recarregar do disco:** as marcas ficam nos mesmos números de linha, até o fim do arquivo.
- **Fechar sem salvar:** as marcas voltam às linhas do último salvamento, para não apontarem para um texto que não existe mais.
- **Explorer:** renomear arquivo ou pasta leva os breakpoints, e apagar os remove. Um arquivo que deixa de ser Python perde os seus.
- **Linha movida pelo debugger:** `EditorArea.breakpoints_landed(path, lines)` troca as marcas pelas linhas reais. É usada a partir da tarefa 4.

## Partes

- **`breakpoints.py`** (Studio, sem Flet): a classe `Breakpoints` guarda as linhas por arquivo, com renomear, apagar e ler/gravar em JSON; `body_line` acha a linha de um `def`. É a fonte da verdade.
- **Página do Monaco:** desenha as marcas, avisa o clique na margem (`breakpoint_click`) e as linhas que mudaram por edição (`breakpoints_moved`).
- **Dart:** passa a repassar ao Python toda mensagem que não trata. Mensagens novas não exigem mais compilar o cliente.
- **Preferências:** um arquivo por projeto (chave `breakpoints:<pasta>`), com caminhos relativos. Com o mesmo projeto aberto em dois Studios, cada um grava só os arquivos em que mexeu. Nada vai para o projeto. Mover a pasta perde os breakpoints.

## Fora do escopo

Breakpoints condicionais, com contagem e logpoints. Lista de breakpoints do projeto.

## Testes

Unidade para `Breakpoints`, `body_line` e `EditorArea` com o Monaco falso. A margem, o F9, o acompanhamento das edições, o Ctrl+Z e a volta depois de reabrir são conferidos no Studio real.
