# Traceback clicável no Console (0.3, tarefa 7)

RF-017. Resolve a pendência "Clicar num traceback não abre o arquivo".

## Objetivo

Ir da linha de um traceback ao código, com o mouse ou o teclado.

## Abordagens

- **Link:** só o trecho `File "...", line N`, sublinhado (**escolhida**); a linha inteira, sem nada que indique o clique.
- **Teclado:** comando "Go to Last Error", F4 (**escolhida**); cada linha como botão, que quebraria a seleção entre linhas. Um trecho de texto do Flet não recebe foco.

## Comportamento

- Todo `File "...", line N` do Console vira link, venha de stderr ou stdout. Nomes entre `<` e `>`, como `<string>`, não.
- O clique abre o arquivo na linha. Os de fora do projeto abrem somente para leitura, e o Alt+← volta para onde o cursor estava. Caminho relativo parte da pasta do projeto, que é a do app.
- F4 vai para o último link que é código do usuário: fora de bibliotecas e de arquivos gerados. Sem nenhum, um aviso.
- A seleção de várias linhas continua: arrastar sobre um link não clica (conferido no Flet 1.1.4).

## Partes

- `pydei.studio.tracebacks`: `split_links(text)` e `last_link(lines, wanted)`, sem Flet.
- `BottomPanel.on_link(path, line)`; os blocos com links usam `spans`, os outros continuam com `value`.
- `EditorArea.go_to(path, line)` e `CodeEditor.get_position()`, para o Alt+←.
