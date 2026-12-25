# Depurar: pausar, continuar e passo a passo (0.3, tarefa 4)

RF-018, §10.3. Usa o `Debugger` (tarefa 2) e os breakpoints (tarefa 3).

## Objetivo

Executar o app em depuração e controlar a execução pela janela principal. Call stack e variáveis são a tarefa 5; parada em exceções, a 6.

## Abordagens

- **Botões:** na barra de hoje, só durante a depuração (**escolhida**); barra flutuante sobre o editor, que cobre código; sempre visíveis, mortos quase o tempo todo.
- **Atalhos:** os do VS Code (**escolhida**); manter o F5 no Run, com as teclas trocadas em relação ao VS Code.

## Comportamento

| Tecla | Ação |
|---|---|
| F5 | Debug; com o app pausado, Continue |
| Ctrl+F5 | Run |
| F6 | Pause |
| F10, F11, Shift+F11 | Step over, into, out |
| Shift+F5, Ctrl+Shift+F5 | Stop, Restart |

- **Barra:** Debug ao lado do Run. Pause (ou Continue), Over, Into e Out aparecem só na depuração. Os mesmos itens ficam no menu Run.
- **Restart** repete o modo em uso.
- **Ao parar:** o Studio vem para a frente, abre o arquivo, destaca a linha e a anuncia ao leitor de tela.
- **Barra de status:** "Debugging", "Paused at arquivo:linha" com o aviso de que a janela do app não responde, ou "Pausing" enquanto o Pause espera o próximo evento.
- **Ao continuar:** a tela só muda se o app não parar de novo em 0,15 s, para não piscar a cada passo.
- **Breakpoints com o app rodando:** vão ao debugger ao mudar, e voltam para a linha em que ele os colocou.
- **Editar durante a depuração:** permitido. O destaque acompanha o texto, e a barra de status avisa "Code changed: restart to apply". No arquivo editado, as marcas que só mudaram de linha com a edição não são reenviadas (o app roda o código antigo) e a resposta do debugger é ignorada. Marcar e desmarcar continuam valendo.

## Partes

- `pydei.studio.debug_controls.DebugControls`: botões, texto de status, estado e a ligação entre `Debugger` e `EditorArea`.
- `CodeEditor.set_current_line(uri, line)`: o destaque, uma decoração do Monaco.
- `EditorArea.on_edited(path)`: um arquivo Python do projeto mudou.
- O `Debugger` não muda.

## Fora do escopo

Lista de threads, "executar até o cursor", trazer a janela do app para a frente ao continuar.
