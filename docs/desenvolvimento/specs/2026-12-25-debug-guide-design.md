# Guia: depurar um app

Tarefa 11 de `TAREFAS03.md` (requisitos §19.6).

- **Abordagens:** página única com exercício e referência (escolhida); duas páginas, que repetiriam os botões e a aba Debug; só ampliar o `run.md`, que já era uma das maiores páginas.
- **Página `docs/guide/debug.md`:** primeiro o exercício, depois a referência, que saiu do `run.md` e da seção de breakpoints do `editor.md`. Essas páginas ficam com um resumo e o link.
- **Exercício:** continua o app de "Your first app" com `initials(name)`, que tem dois erros. `split(" ")` falha com o espaço no fim do nome (parada no erro, variáveis, call stack). `letters = word[0]` não dá mensagem e mostra só a última inicial (breakpoint, Into, Over). Um teste confere que o código da página tem esses dois erros e que as correções funcionam.
- **Imagens:** `debug-error.png` e `debug-step.png` são novas, e `studio.png` foi refeita. `designer.png` e `app.png` continuam iguais à interface atual e não mudaram.
- A página inicial e o README deixam de dizer que não há debugger.
