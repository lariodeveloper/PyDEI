# Escolher arquivos e pastas (tarefa 27 da 0.4, RF-011)

Aprovado em 2026-12-27, com a janela de salvar do próprio Windows.

## Objetivo

O código do aplicativo pede um arquivo ou uma pasta com as janelas do Windows e recebe um `Path`, sem usar o Flet.

## Abordagens

1. **Funções, como `show_message` (escolhida).** Uma linha de código, em versões comum e `async`.
2. **Componentes não visuais, como o TOpenDialog do Delphi.** Mais itens na árvore para o que é uma linha.

Para as janelas: abrir e escolher pasta usam o `FilePicker` do Flet, que já abre a janela do Windows e bloqueia o aplicativo. Salvar usa a do Windows direto (`GetSaveFileNameW`, por `ctypes`), porque a do Flet esvazia o arquivo existente assim que a pessoa confirma a substituição: se o aplicativo falhasse ao gerar o novo, o antigo já teria sido perdido.

## Funções

| Função | Retorno |
|---|---|
| `open_file(title="", types=(), folder=None)` | `Path`, ou `None` se a pessoa cancelar |
| `open_files(title="", types=(), folder=None)` | Lista de `Path`, vazia se cancelar |
| `save_file(name="", title="", folder=None)` | `Path`, ou `None` |
| `choose_folder(title="", folder=None)` | `Path`, ou `None` |

Cada uma tem a versão `_async`.

- `types`: extensões, com ou sem o ponto (`"pdf"`, `".pdf"`). Um texto sozinho vale como uma. Sem nenhuma, todos os arquivos.
- `folder`: a pasta em que a janela abre. Uma que não existe é ignorada: com ela, a chamada do Flet não responde.
- `save_file`: o tipo vem da extensão de `name`, que o Windows completa se a pessoa não digitar uma. Caracteres que um nome de arquivo não aceita viram `-` (`Conta 12/2026.pdf`). Não cria nem altera arquivo.

## Fora do escopo

Um campo pronto com o botão "…" e arrastar arquivos do Windows para o aplicativo. Linux e macOS precisam de outra janela de salvar.
