# Parada em exceções (0.3, tarefa 6)

RF-018, §10.3. Usa a pausa (tarefa 4) e a aba Debug (tarefa 5).

## Objetivo

O app em depuração para na linha que causou o erro, com o erro e as variáveis à vista.

## O que foi medido

Com o debugpy 1.8.23 e o `dispatch` do runtime, o filtro `userUnhandled` para uma vez em erros de evento (`def` e `async def`), de threads e de fora de eventos. Num erro dentro de uma biblioteca, para na linha do usuário que a chamou. Não para em erros tratados nem em tarefas canceladas. O filtro `raised` para nos tratados e repete paradas, por isso não é oferecido.

O debugpy junta avisos aos textos: `KeyError       (note: full exception trace is shown...)` no tipo e `sync (Current frame)` nos nomes da pilha. O Studio os retira. A causa de um erro (`raise ... from`) vem como níveis extras da pilha, mostrados como "(cause)".

## Abordagens

- **O erro:** embaixo da linha, no editor (**escolhida**); no topo da aba Debug, longe do código.
- **Ligar e desligar:** caixa na aba Debug (**escolhida**); item no menu Run, pouco visível.

## Comportamento

- Embaixo da linha aparecem o tipo e a mensagem. A barra de status diz "Stopped by KeyError at main_window.py:12", e o leitor de tela anuncia o erro com a mensagem.
- "Stop on errors" vem ligada, vale na hora com o app rodando e é lembrada nas preferências (`stop_on_errors`).
- Ao continuar, o app segue como hoje: aviso na janela e traceback no Console. O runtime não muda.

## Partes

- `Stop.error` e `Stop.text`: tipo e mensagem do erro. `Debugger.set_exceptions(filters)`.
- `CodeEditor.set_current_line(uri, line, message)`: a mensagem é uma *view zone* do Monaco, texto puro.
- `DebugPanel.errors`: a caixa.
