# Tarefas da versão 0.3

A versão 0.3 entrega o **debugger** (requisitos §13.2 e §21.8, RF-018): breakpoints, step over, step into, step out, variáveis, call stack e parada em exceções. Ela também resolve as pendências de execução que dependem dele.

Este arquivo divide a 0.3 em partes menores, como o `TAREFAS02.md` fez com a 0.2. Cada parte é especificada, planejada, implementada, testada e revisada sozinha, e entra no `develop` por uma pull request própria. Quando todas estiverem prontas, a versão vai para o `main` por uma release do git flow.

## Como executar cada tarefa

1. **Branch:** `git flow feature start <slug>`, criada a partir do `develop`. Use `git flow bugfix start <slug>` para correções.
2. **Brainstorming:** rode o `superpowers:brainstorming` com o texto da tarefa (objetivo, escopo e perguntas abertas). Leia antes as seções indicadas dos requisitos e da especificação.
3. **Spec:** grave em `docs/desenvolvimento/specs/AAAA-MM-DD-<slug>-design.md`.
4. **Plano:** `superpowers:writing-plans`, gravado em `docs/desenvolvimento/plans/AAAA-MM-DD-<slug>.md`.
5. **Implementação:** em TDD, seguindo o plano. O que muda a tela é conferido no Studio real.
6. **Fechamento:**
   - Registre em `docs/pendencias.md` o que ficou para depois, e retire o que foi resolvido.
   - Atualize os requisitos (§23) e a especificação quando uma decisão mudar.
   - Atualize o guia (`docs/guide/`) quando o uso do Studio mudar.
   - Marque a tarefa como concluída na tabela abaixo.
7. **Pull request:** abra a PR para o `develop` (não para o `main`) e faça o merge depois da revisão.

Os passos da release estão na tarefa 12.

## Situação

| # | Tarefa | Requisitos | Depende de | Situação |
|---|---|---|---|---|
| 1 | Validação técnica do debugpy | RF-018, §10.3, §13.2 | — | Concluída |
| 2 | Cliente do debugger | RF-018 | 1 | Concluída |
| 3 | Breakpoints no editor | RF-018 | 1 | Concluída |
| 4 | Depurar: pausar, continuar e passo a passo | RF-018, §10.3 | 2, 3 | Concluída |
| 5 | Call stack e variáveis | RF-018 | 4 | Concluída |
| 6 | Parada em exceções | RF-018, §10.3 | 4 | Concluída |
| 7 | Traceback clicável no console | RF-017 | — | Concluída |
| 8 | Fechamento gracioso e erros de layout | RF-017 | — | Concluída |
| 9 | Configurações de execução | §13.1, RF-017 | 4 | Concluída |
| 10 | Pendências da 0.2 marcadas para a 0.3 | `docs/pendencias.md` | — | Concluída |
| 11 | Guia: depurar um app | §19.6 | 5, 6, 9 | Concluída |
| 12 | Aceitação e release 0.3.0 | todos acima | 1–11 | Concluída |

A tarefa 1 veio antes de tudo o que é debugger, e as tarefas 2 a 6 já estão ajustadas ao resultado dela. As tarefas 7, 8 e 10 não dependem do debugger e podem entrar a qualquer momento.

---

## 1. Validação técnica do debugpy

**Objetivo:** antes de construir o debugger, confirmar que o debugpy funciona com um app Flet do PyDEI e decidir como o Studio conversa com ele. É uma tarefa de investigação, com protótipos descartáveis em `spikes/`. O resultado é uma decisão registrada na especificação, não código de produto.

**O que já se sabe:**
- O debugpy (1.8.23) tem licença MIT e pacotes para Python 3.12 a 3.15 no Windows, e um pacote em Python puro como reserva.
- Ele conversa pelo Debug Adapter Protocol (DAP), o mesmo do VS Code: mensagens JSON com `Content-Length`, como no language server, mas com outro formato de mensagem. O `pylsp_jsonrpc`, usado no `lsp.py`, não serve inteiro.
- No runtime do PyDEI, eventos `def` rodam numa thread de trabalho, e eventos `async def` rodam no loop do Flet.
- O app é um processo Python com um `flet.exe` filho. Uma pausa no Python não para o `flet.exe`.

**Escopo:** protótipos sobre o `examples/hello` e o `examples/notes` que respondam:
- O breakpoint para num evento `def`, num `async def` e no `on_load`? O passo a passo funciona depois de um `await`?
- O que acontece com a janela do app durante uma pausa longa (5 minutos): ela volta a funcionar ao continuar, ou o `flet.exe` se desconecta?
- Com o app pausado, dá para pausar só a thread do evento, ou todas param?
- Quanto o debugger atrasa a abertura do app (RNF-006: até 5 s)?
- Os caminhos de arquivo batem com os do editor (maiúsculas, acentos, espaços)?
- O Stop encerra o app, o `flet.exe` e o adaptador, sem deixar processos?

**Perguntas para o brainstorming:**
- **De onde vem o debugpy?** Opções: dependência do Studio, injetada no processo do app; ou instalado no `.venv` do projeto. A primeira não suja o projeto do usuário, mas o Python do projeto pode ser outro (3.12 com o Studio em 3.14).
- O RNF-014 pede ferramentas de análise em Python puro. O debugger entra nessa regra? O pacote para Windows tem partes compiladas, que o deixam mais rápido.

**Pronto quando:** a especificação tem a decisão, com o resultado de cada protótipo, e as tarefas 2 a 6 são ajustadas conforme ela.

**Resultado:** o debugpy serve. Ele fica só no Studio e executa o app com o Python do projeto; numa pausa, o app inteiro para. Resultados e decisões em `docs/desenvolvimento/specs/2026-12-25-debugpy-validation-design.md`.

## 2. Cliente do debugger

**Objetivo:** um módulo do Studio, sem Flet, que abre o app com o debugpy e conversa com ele pelo DAP. É a base das tarefas 4, 5 e 6, testável sem janelas, como o `lsp.py`.

**Escopo:**
- `debugpy` como dependência do `pydei-studio`, com o debugpy (MIT) e o `pydevd` (EPL-1.0) em `THIRD_PARTY_LICENSES.md`.
- Abrir o app pelo `AppRunner`, com o Python do projeto e outro comando: `<pasta do debugpy> --listen 127.0.0.1:<porta livre> --wait-for-client <arquivo>`. A saída no console não muda.
- `PYDEVD_DISABLE_FILE_VALIDATION=1` no ambiente, para evitar um aviso no console.
- Tentativas curtas de conexão (0,1 s), porque as longas atrasam a abertura do app.
- Mensagens do DAP: pedidos, respostas e avisos, com prazo para as respostas.
- Sequência de início: `initialize`, `attach`, breakpoints e `configurationDone`. O `attach` leva as `rules` que tiram o `pydei-runtime` e o `pydei-core` do código do usuário.
- Avisos de pausa e continuação. O fim do app é decidido pelo processo, não pelas mensagens.
- Encerrar sem deixar processos, inclusive com o app pausado e quando o Studio fecha.
- Um servidor falso nos testes, como o `fake_lsp.py`, e pelo menos um teste com o debugpy real.

**Perguntas para o brainstorming:**
- O app pausado fica congelado se o Studio cair sem se despedir do debugger. Tratar agora ou manter como pendência?

**Pronto quando:** um teste com o debugpy real para num breakpoint, lê uma variável, continua e termina sem processos sobrando.

## 3. Breakpoints no editor

**Objetivo:** marcar e desmarcar breakpoints na margem do editor (RF-018).

**Escopo:**
- Clique na margem e atalho F9 na linha do cursor.
- Marca na margem, com cor própria nos temas claro e escuro.
- A marca acompanha a linha quando o texto acima muda.
- Breakpoints guardados por projeto e devolvidos ao reabrir o arquivo e o Studio.
- Renomear ou apagar o arquivo no Explorer atualiza os breakpoints.
- Mover a marca para a linha que o debugger devolver: numa linha que não executa, como um comentário, ele move o breakpoint para uma próxima.

**Fora do escopo:** breakpoints condicionais, com contagem de passagens e logpoints.

**Perguntas para o brainstorming:**
- Onde guardar? São preferências da pessoa, então não deveriam ir para o `pyproject.toml` nem para o Git.
- Na linha de um `def` ou `class`, o app para ao importar o arquivo, e não quando o método é chamado. Avisar, mover para a primeira linha do corpo ou aceitar?
- Breakpoints no `_ui.py` gerado e em arquivos de bibliotecas, que abrem somente para leitura: permitir?

**Pronto quando:** os breakpoints aparecem, acompanham as edições e continuam lá depois de fechar e abrir o Studio.

## 4. Depurar: pausar, continuar e passo a passo

**Objetivo:** executar o app em modo de depuração e controlar a execução pelo Studio (RF-018).

**Escopo:**
- Botão Debug na barra, ao lado do Run, e itens no menu Run (pendência "Modo debug na barra de ferramentas").
- Ao parar, o Studio vem para a frente, abre o arquivo e destaca a linha atual.
- Continue, Pause, Step over, Step into, Step out, Stop e Restart, com botões e atalhos.
- Estado "Paused" na barra de status, dizendo que a janela do app não responde até o Continue. Os cliques feitos nela durante a pausa são entregues ao continuar.
- Estado de pausa pedida: com o app ocioso, o Pause só para no próximo evento.
- Colocar e retirar breakpoints com o app em execução.
- Eventos `def` e `async def` (§10.3).
- Step into fica no código do usuário e não entra no Flet nem no runtime.

**Perguntas para o brainstorming:**
- Atalhos: os do VS Code (F5 depura, Ctrl+F5 executa) mudariam o F5 de hoje, que executa. Manter o F5 no Run e dar outro atalho ao Debug?
- Editar o código com o app pausado deixa a linha destacada errada. Avisar, bloquear ou aceitar?

**Pronto quando:** no `examples/notes`, um breakpoint em `on_add_button_click` para o app, o passo a passo anda pelas linhas e o Continue devolve o controle à janela do app.

## 5. Call stack e variáveis

**Objetivo:** com o app pausado, ver onde ele está e o valor das variáveis (RF-018).

**Escopo:**
- Aba Debug no painel inferior, ou ícone na barra de atividades, conforme o desenho escolhido.
- Call stack com função, arquivo e linha. Um clique abre o arquivo na linha e mostra as variáveis daquele nível.
- Variáveis locais e globais em árvore, com os filhos carregados só ao expandir.
- Valores longos cortados, com o texto completo ao pedir.
- Componentes do PyDEI legíveis: `self.note_field` mostra nome, tipo e propriedades, e não os detalhes do Flet.

**Fora do escopo:** lista de threads (a pausa para o app inteiro), alterar valores, janela de watch e avaliar expressões no console. O brainstorming pode trazer uma delas, se sair barata.

**Perguntas para o brainstorming:**
- Onde fica: painel inferior, barra lateral ou os dois? Fazer mockups antes.
- Mostrar o valor ao passar o mouse sobre a variável no editor?
- Quem deixa o componente legível: o `__repr__` do runtime, que também serve ao `print`, ou uma regra no Studio?

**Pronto quando:** com o `examples/notes` pausado, a pilha mostra `on_add_button_click`, e dá para ler `note` e o texto do `note_field`.

## 6. Parada em exceções

**Objetivo:** o app para na linha que causou o erro, com as variáveis à vista (RF-018).

**O que já se sabe:** o `dispatch` do runtime captura toda exceção dos eventos, para mostrar o aviso no app sem derrubá-lo (§10.3). Para o debugpy, essas exceções são tratadas, então a opção comum "exceções não tratadas" não pararia nelas. É o caso mais frequente num app PyDEI. O filtro `userUnhandled` do debugpy resolve: com as `rules` da tarefa 2, ele para na linha do erro em `def` e em `async def`, ignora os erros que o usuário trata, e o runtime não muda.

**Escopo:**
- Parar nas exceções que saem de um evento do usuário, `def` ou `async def`, e nas não tratadas fora de eventos.
- Mostrar o tipo e a mensagem do erro junto da linha.
- Ligar e desligar a parada em exceções.
- Ao continuar, o app segue como hoje: aviso na janela e traceback no console.

**Perguntas para o brainstorming:**
- Oferecer também "parar em toda exceção", inclusive nas tratadas? É outro filtro do debugpy (`raised`) e custa pouco.

**Pronto quando:** um erro proposital num evento `def` e num `async def` para o app na linha do erro, e um `try/except` do usuário não para.

## 7. Traceback clicável no console

**Objetivo:** clicar numa linha de traceback abre o arquivo naquela linha (pendência do console).

**Escopo:**
- Reconhecer `File "...", line N` no texto do console.
- Abrir com o `CodeEditor.reveal`. Arquivos de fora do projeto abrem somente para leitura, como no "ir para definição".
- Aparência de link e uso pelo teclado.
- Continuar podendo selecionar e copiar o texto do console.

**Pronto quando:** um erro proposital no `examples/hello` leva à linha certa com um clique.

## 8. Fechamento gracioso e erros de layout

**Objetivo:** resolver duas pendências de execução que confundem quem está testando o app.

**Escopo:**
- **Stop gracioso:** o Stop pede ao app que feche, espera um prazo curto e só então encerra o processo. Hoje ele é encerrado sem aviso e pode perder dados que estava gravando.
- **Erros de layout do Flutter:** hoje viram uma caixa cinza, sem mensagem. Descobrir se dá para levá-los ao console durante o desenvolvimento.

**Perguntas para o brainstorming:**
- Como o Studio avisa o app: fechando a janela, por um sinal ou por uma mensagem ao runtime?
- Os erros de layout aparecem no `flet.exe` padrão, ou só com um cliente compilado em modo debug? Se só assim, a tarefa vira documentação e a pendência continua.

**Pronto quando:** um app que grava um arquivo ao fechar grava também pelo Stop, e há uma decisão registrada sobre os erros de layout.

## 9. Configurações de execução

**Objetivo:** guardar formas de executar o app, com argumentos e variáveis de ambiente (§13.1), que valem para o Run e para o Debug.

**Escopo:**
- Configurações com nome: arquivo, argumentos, variáveis de ambiente e pasta de trabalho.
- Escolha da configuração na barra, no lugar da lista de arquivos de hoje.
- Janela para criar, editar e apagar.
- Configurações salvas com o projeto.

**Perguntas para o brainstorming:**
- Guardar em `[tool.pydei]`, no `pyproject.toml`, como manda a decisão de não haver outro arquivo de projeto? Variáveis podem conter senhas, e esse arquivo vai para o Git.
- A escolha atual (último arquivo executado) deve ser lembrada entre sessões?

**Pronto quando:** duas configurações com argumentos diferentes funcionam no Run e no Debug, e continuam lá ao reabrir o projeto.

## 10. Pendências da 0.2 marcadas para a 0.3

**Objetivo:** resolver os itens pequenos de `docs/pendencias.md` marcados para a 0.3 que não têm tarefa própria.

**Escopo:**
- Cores do Monaco repetidas no `index.html`, sem teste que as amarre ao `theme.py`.
- Atraso do clique simples ao selecionar um componente.
- Duplo clique num componente antes de a janela principal ficar pronta: não faz nada e não avisa.
- Aparência do Run desabilitado, nunca conferida na tela.
- O que mais for marcado para a 0.3 até lá.

**Pronto quando:** `docs/pendencias.md` não tem itens marcados para a 0.3, ou os que sobraram foram remarcados com o motivo.

## 11. Guia: depurar um app

**Objetivo:** ensinar a depurar no guia do usuário, em inglês (§19.6).

**Escopo:**
- Página nova: breakpoints, passo a passo, variáveis, call stack e exceções, com imagens.
- Atualizar as páginas de execução, atalhos e console.
- Um exercício com o app do tutorial: encontrar um erro proposital.

**Pronto quando:** `mkdocs build --strict` passa, e o exercício funciona seguindo só o texto.

## 12. Aceitação e release 0.3.0

**Objetivo:** verificar a versão inteira e publicá-la no `main` pela release do git flow.

**Escopo:**
- Critérios de aceitação da 0.3, escritos no começo desta tarefa a partir do RF-018 e do §10.3.
- Repetir os critérios da 0.2 que a 0.3 pode ter quebrado: execução, tempo de abertura do app e edição com a aba aberta.
- Montar e depurar um app de teste usando apenas o PyDEI (§21.8).
- Relatório `docs/desenvolvimento/aceitacao-0.3.md`.
- Suíte completa em Python 3.12 e 3.14, cobertura e ruff.
- Versão `0.3.0` nos `pyproject.toml` dos pacotes e do cliente, no About e no `README.md`.
- Release, depois do merge da PR e do ok do dono:

```bash
git flow release start 0.3.0
git flow release finish 0.3.0      # faz o merge em main e develop e cria a tag
git push origin main develop 0.3.0
```

- GitHub Release com as novidades em inglês, e conferência do site publicado.

**Pronto quando:** a tag `0.3.0` está no `main`, e o relatório de aceitação mostra todos os critérios atendidos.

---

## Fora da versão 0.3

| Item | Versão |
|---|---|
| Breakpoints condicionais, com contagem e logpoints | Pós-1.0 (o RF-018 não exige) |
| Alterar variáveis e janela de watch | Pós-1.0 (o RF-018 não exige) |
| Depurar testes e anexar a um processo já aberto | Pós-1.0 |
| Modo de confiança do projeto | 0.4 ou antes, se o Studio passar a abrir projetos de terceiros |
| Undo/redo, copy/paste, componentes novos e preview no designer | 0.4 |
| CLI, build de instalador e Python embutido no Studio | 0.5 |
| Reduzir a memória do Studio (RNF-007) | 1.0 |
