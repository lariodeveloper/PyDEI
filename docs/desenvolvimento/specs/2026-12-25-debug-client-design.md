# Cliente do debugger

Tarefa 2 do `TAREFAS03.md`. Requisito: RF-018. Data: 2026-12-25. Situação: aprovada. Parte da validação em `2026-12-25-debugpy-validation-design.md`.

## Objetivo

Um módulo do Studio, sem Flet, que abre o app com o debugpy e conversa com ele. É a base das tarefas 4 (controles), 5 (pilha e variáveis) e 6 (exceções). Esta tarefa não muda a tela.

## Abordagens

- **A (escolhida): uma classe `Debugger` ao lado do `AppRunner`.** O `AppRunner` continua dono do processo e do console, e ganha só a opção de abrir o app pelo debugpy. O Stop e a saída usam o mesmo código nos dois modos.
- **B: um `DebugRunner` que herda do `AppRunner`.** Mistura processo e conversa, e o Studio teria que trocar de objeto entre Run e Debug.

## `AppRunner.start(debug=False)`

Com `debug=True`, escolhe uma porta livre, guarda em `debug_port` e executa `<python do projeto> <pasta do debugpy> --listen 127.0.0.1:<porta> --wait-for-client --configure-subProcess False <arquivo>`, com `PYDEVD_DISABLE_FILE_VALIDATION=1`. Sem `debug`, nada muda, e `debug_port` é `None`.

**`subProcess` desligado:** no padrão do debugpy, um app que abre outro processo Python fica travado, porque o processo filho espera um cliente que nunca chega (conferido nesta tarefa). Desligado, o filho roda normalmente, mas não é depurado.

## `Debugger` (`debugger.py`)

- `start(breakpoints, exceptions)`: abre o app e volta na hora; a conexão acontece numa thread. Breakpoints são um dicionário de arquivo para linhas (a partir de 1), e exceções são os filtros do debugpy.
- `set_breakpoints(path, lines)`: troca os breakpoints de um arquivo, também com o app em execução.
- `resume()`, `pause()`, `step_over()`, `step_into()`, `step_out()`.
- `request(command, **arguments)`: qualquer outro pedido, com um `Future` como resposta. A tarefa 5 usa para pilha e variáveis.
- `stopped`: onde o app está parado, ou `None`.

Todo pedido tem prazo de 10 s. Quando a conexão acaba, os pedidos pendentes falham na hora.

**Avisos**, chamados em threads do cliente:

- `on_stopped(stop)`: motivo, texto, thread, arquivo e linha.
- `on_resumed()`: o app voltou a andar, ou terminou enquanto estava parado.
- `on_breakpoints(path, lines)`: a linha real de cada breakpoint, na ordem dos pedidos. O debugpy devolve a linha já movida na resposta do pedido, mesmo antes de o arquivo ser importado.

O fim do app chega pelo `on_exit` do `AppRunner`, como hoje.

## Erros

- **Sem conexão em 30 s**, ou início recusado: o console explica o motivo, e o app é encerrado. Sem isso, ele esperaria para sempre.
- **App que termina antes da conexão** (Python quebrado, por exemplo): as tentativas param, e o console mostra o que o processo escreveu.
- **Restart ou Stop:** os avisos da execução anterior são ignorados.

## Fora do escopo

- Botões, atalhos e linha destacada (tarefa 4).
- App congelado se o Studio cair durante uma pausa: continua em `docs/pendencias.md`.
- Depurar processos Python filhos.

## Testes

Um servidor falso para prazos, erros e conexão perdida. Com o debugpy real: parar num breakpoint, ler uma variável, continuar e terminar; passo a passo; pausar; breakpoint com o app rodando; breakpoint movido; Stop em pausa sem processos sobrando; app com processo Python filho.
