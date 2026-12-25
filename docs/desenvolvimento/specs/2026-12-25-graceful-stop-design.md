# Stop gracioso e erros da tela (0.3, tarefa 8)

RF-017. Resolve as pendências "Stop encerra o app sem fechamento gracioso" e "Erros de layout do Flutter não aparecem em lugar nenhum".

## Objetivo

O Stop deixa o app terminar o que estava fazendo, e os erros que hoje viram uma caixa cinza aparecem no Console.

## Abordagens para o Stop

- **Pedir à janela que feche**, com `taskkill` sem `/F` (**escolhida**): é o caminho do X, só muda o Studio e serve a qualquer app Flet.
- Mensagem do Studio ao runtime: um canal novo, e só para apps PyDEI.
- Ctrl+Break: o Flet não trata esse sinal no Windows, e o app terminaria sem salvar.

## Comportamento do Stop

- O Studio pede que a janela feche e espera até 5 s. Se o app não terminar, encerra a árvore de processos e avisa no Console.
- Um segundo Stop durante a espera encerra na hora.
- App sem janela ou parado no debugger: encerrado na hora, porque não tem como responder. O `taskkill` só escreve no stdout quando havia uma janela a quem pedir.
- Vale também para o Restart, a troca de Python e o fechamento do Studio, que espera sem travar a tela.
- Fora do Windows continua o SIGTERM de hoje.
- Um processo que o próprio app abriu e deixou rodando continua vivo depois do fechamento gracioso, como ao fechar pelo X.

## Erros da tela

- O `flet.exe` padrão já envia esses erros ao `page.on_error`; não é preciso um cliente em modo debug. O runtime escreve cada mensagem diferente uma vez no stderr, como `Display error: ...`.
- O prefixo não é "Layout error" porque o mesmo canal traz outros erros, como o de uma imagem que não carrega.
- A mensagem é a do Flutter, sem o nome do componente. Nem todo erro de layout chega: o modo release não confere tudo (conteúdo que não cabe, por exemplo).

## Fora

- Evento `on_close` do formulário. Por enquanto, o que roda ao fechar vai depois do `run(...)` no `main.py`.
