# Execução e console: design

Tarefa 3 de `TAREFAS02.md`. Requisitos: RF-017 (executar, parar e reiniciar, com console de logs e erros) e RNF-006 (app executado em até 5 s).

## Intenção

Hoje o Run abre `python src/main.py` sem capturar a saída. Os `print` e os tracebacks vão para o terminal que iniciou o Studio, ou se perdem. A partir da 0.2, o PyDEI é usado para criar apps de teste, e para isso é preciso ver o que o app escreve e onde ele quebra, sem sair do Studio.

## Objetivos

- Console com o stdout e o stderr do app em tempo real.
- Linhas do stderr destacadas (os tracebacks dos handlers já vão para o stderr, via `report_error` do runtime).
- Limpar o console.
- Run, Stop e Restart, e a indicação de "em execução" na barra de ferramentas.
- A janela do app abre na frente do Studio (pendência da 0.1).
- O tempo até a janela aparecer é medido (RNF-006: até 5 s).
- Pendências do ambiente marcadas para esta tarefa:
  - erro do `uv sync` no console, em vez de num diálogo sem rolagem;
  - `OSError` do subprocess do uv tratado;
  - fechar o Studio durante o sync não espera o uv.

## Fora do escopo

- Configurações de execução (argumentos, variáveis de ambiente).
- Debugger (0.3).
- Clicar num traceback para abrir o arquivo. Depende do editor (tarefa 6) e fica para a tarefa 8.
- Erros de layout do Flutter (a caixa cinza). Continua pendente para a 0.3.
- Outras abas no painel inferior (Terminal etc.). Só a estrutura de abas entra agora.
- Redimensionar o painel arrastando a borda.
- Copiar várias linhas do console de uma vez.
- Fechamento gracioso do app no Stop. Continua pendente para a 0.3.

## Antiobjetivos

- O console não pode travar a interface do Studio, mesmo quando o app escreve muito.
- O runner não importa Flet. A lógica do console é testável sem janela.

## Abordagens consideradas

1. **Threads de leitura no `AppRunner`, com callbacks (escolhida).** O app roda com stdout e stderr em pipes separados. Uma thread por pipe entrega as linhas a um callback, e a janela leva as linhas para o loop do Flet.
   - Mantém o runner sem Flet e testável com processos reais, como os testes atuais.
   - Distingue o stderr do stdout, e é isso que permite destacar os erros.
   - Custo aceito: a ordem relativa entre linhas de stdout e stderr escritas quase ao mesmo tempo pode trocar.
2. **`asyncio.create_subprocess_exec` no loop do Flet.** Rejeitada. Depende de o loop do Flet ser o Proactor no Windows, e prende o runner ao loop da interface.
3. **Um pipe só (stderr junto com stdout).** Rejeitada. A ordem fica perfeita, mas o destaque dos erros passaria a ser adivinhado pelo texto.

## Decisões do dono

- O console fica num **painel inferior recolhível**, abaixo da área de design, em toda a largura da janela. Ele abre sozinho no Run.
- O painel inferior tem **abas, como o do VS Code**. Por enquanto existe só a aba "Console", e outras (Terminal, outros consoles) entram depois sem mudar a estrutura.
- A captura segue a abordagem 1.

## Design

### Runner (`pydei/studio/runner.py`, sem Flet)

- `AppRunner(project_root, python, on_output, on_exit)`:
  - `on_output(stream: str, line: str)`, com `stream` igual a `"stdout"` ou `"stderr"`;
  - `on_exit(code: int)`.
  - Os dois callbacks são chamados a partir das threads de leitura.
- `start()`:
  - Abre o processo com `stdout=PIPE` e `stderr=PIPE`.
  - O ambiente recebe `PYTHONUNBUFFERED=1`, para os `print` chegarem na hora, e `PYTHONIOENCODING=utf-8`, para a decodificação ser previsível no Windows.
  - O `VIRTUAL_ENV` do projeto continua como hoje.
  - Inicia uma thread daemon por pipe. Cada uma lê em binário, decodifica em UTF-8 com `errors="replace"`, tira o fim de linha (`\r\n` ou `\n`) e chama `on_output`.
  - Uma terceira thread (ou a última thread de leitura a terminar) espera os dois pipes fecharem, chama `wait()` e depois `on_exit(returncode)`.
- `stop()` continua como hoje (`taskkill /T /F`). Depois de encerrar o processo, `stop()` espera as threads de leitura terminarem, com um limite de 2 s.
  - Assim, toda a saída da execução antiga, inclusive um traceback escrito no momento do Stop, chega ao console antes do separador da execução seguinte. Nada é descartado.
  - *Decisão do redator.*
- Uma execução encerrada por `stop()` ou por `start()` (que chama `stop()` antes) não pode chamar o `on_exit` da execução nova. Cada execução tem seu próprio processo e suas próprias threads, e os callbacks devem saber a qual execução pertencem: por exemplo, um contador de execução que a janela compara.

### Modelo do console

- Cada linha tem um tipo: `"out"`, `"err"` ou `"info"`.
- O console guarda no máximo 5 000 linhas. Quando passa do limite, as mais antigas saem.
- **Revisão depois do teste manual:** o modelo separado (`ConsoleBuffer`) foi retirado. Com uma linha por `ft.Text`, um app que imprime sem parar travava o Studio, porque cada ciclo criava 5 000 controles.
  - Agora o próprio painel guarda as linhas em blocos de até 100 linhas seguidas do mesmo tipo, e cada bloco é um único `ft.Text`.
  - O intervalo entre os desenhos cresce para 3 vezes o tempo gasto no último ciclo, quando esse ciclo foi lento.
- Linhas `info` são do próprio Studio, com texto fixo de `strings.py`:
  - separador de execução, por exemplo `▶ Run 14:32:05`;
  - `Process exited with code N`;
  - `Process stopped`, quando o fim veio do Stop ou do Restart;
  - mensagens do ambiente (preparando, falha do sync).

### Painel inferior (`pydei/studio/bottom_panel.py`, Flet)

- Fica abaixo da área de design, em toda a largura da janela, com altura fixa de cerca de 200 px quando aberto.
- O cabeçalho tem as abas à esquerda (hoje só "Console") e, à direita, as ações da aba ativa (Clear) e o botão de recolher ou expandir.
- Recolhido, o painel mostra só o cabeçalho.
- A aba Console é uma lista com rolagem automática para o fim e texto monoespaçado, com uma linha por item:
  - `err` na cor de erro do tema;
  - `info` em cor secundária ou itálico;
  - `out` na cor normal.
- **Atualização em lote:** as linhas recebidas das threads entram numa fila. Elas são levadas ao loop do Flet e desenhadas em lotes, no máximo cerca de 10 vezes por segundo. Assim um app que escreve sem parar não trava o Studio.
- Como as abas são montadas fica a critério do builder. O requisito é que uma aba nova seja um título mais um conteúdo, sem reescrever o painel.

### Barra de ferramentas e fluxo

- Botões:
  - **Run**: desabilitado com o app em execução.
  - **Stop**: habilitado só com o app em execução.
  - **Restart**: habilitado só com o app em execução. Faz Stop e depois o mesmo fluxo do Run.
- Indicador "Running" (ícone e texto) visível enquanto o app roda. Ele some quando o processo termina, inclusive quando o usuário fecha a janela do app.
- Fluxo do Run, que agora inclui o Restart:
  1. salvar;
  2. parar o app;
  3. expandir o painel e escrever o separador;
  4. preparar o ambiente;
  5. iniciar o app.
- O console **não** é limpo a cada execução. O separador marca o começo de cada uma, e o limite de linhas cuida do tamanho.
- Fechar o Studio continua parando o app.

### Ambiente (`pydei/studio/environment.py`)

- O sync escreve uma linha `info` no console ("Preparing Python environment…"). Isso vale também para o sync feito ao abrir o projeto.
  - O painel só expande sozinho no Run ou quando o sync falha.
  - Assim, o "See the console" do diálogo sempre aponta para um painel aberto.
  - *Decisão do redator.*
- Quando falha, a saída do uv vai para o console (linhas `err`, sem o corte de 20 linhas), e o diálogo fica curto: "uv sync failed. See the console.", com os botões Recreate e Close. Isso resolve a pendência do diálogo sem rolagem.
- `OSError` do subprocess:
  - `FileNotFoundError` do executável do uv continua virando `UvNotFoundError`;
  - outros `OSError` (pasta do projeto sumiu, por exemplo) viram `SyncError` com a mensagem do erro.
- O `run_sync` passa a guardar o processo do uv de modo que a janela consiga encerrá-lo ao fechar o Studio. Assim, fechar a janela durante o sync não deixa o processo do Studio vivo esperando o uv.

### Janela do app na frente (`pydei-runtime`)

- O `AppRunner` define a variável de ambiente `PYDEI_STUDIO=1` ao iniciar o app.
- Com essa variável definida, o `run()` do runtime chama `page.window.to_front()` depois de montar a página, para o app abrir na frente do Studio.
- Sem a variável, os apps distribuídos não tomam o foco ao abrir.
- *Decisão do redator.* O runtime vai junto com os apps do usuário, e roubar o foco é um comportamento que só faz sentido durante o desenvolvimento.
- Testes:
  - o runner define a variável;
  - o runtime só chama `to_front` com ela (com um `page` falso).
- O Windows só deixa um processo trazer a própria janela para a frente em certas condições. Se isso não funcionar, o builder registra o resultado em `docs/pendencias.md`, em vez de buscar outra solução nesta tarefa.

### Medição do RNF-006

- Teste automatizado, só no Windows: executa o `examples/hello` com o `AppRunner` e o interpretador do `.venv` do exemplo, já sincronizado, e verifica o tempo até a janela com o título do formulário existir (`FindWindowW` via `ctypes`).
  - Meta: até 5 s, sem contar o `uv sync`.
  - Pulado quando a variável `CI` está definida, porque não está provado que a janela abre no runner do GitHub, e quando o `.venv` do exemplo não existe.
- O tempo medido entra no relatório de aceitação da 0.2.

## Testes

- `test_runner.py`:
  - stdout e stderr chegam separados e em ordem dentro de cada stream;
  - UTF-8 com acentos;
  - linhas com `\r\n`;
  - `print` sem flush aparece antes do fim do processo (prova o `PYTHONUNBUFFERED`);
  - `on_exit` recebe o código de saída;
  - Stop seguido de Start não chama o `on_exit` da execução nova com o código da antiga;
  - os testes atuais continuam valendo.
- `test_console.py`:
  - limite de linhas;
  - `clear`;
  - tipos de linha.
- `test_environment.py`:
  - `OSError` vira `SyncError`;
  - saída completa do uv disponível no `SyncError`.
- Teste de tempo do RNF-006, descrito acima.
- Painel e barra de ferramentas: roteiro manual. É o critério de pronto da tarefa: o `examples/hello` executa e mostra os `print`, um erro proposital aparece destacado, e Restart e Stop funcionam.

## A critério do builder

- Como montar as abas no Flet 1.x: conferir a API com o agente `flet-specialist`.
- Como levar as linhas para o loop do Flet (`page.run_task`, `call_soon_threadsafe` ou outro meio), respeitando o lote de cerca de 100 ms.
- Ícones e cores exatos, dentro do tema do Studio.
- Como identificar a execução nos callbacks (contador, objeto por execução).
- Textos novos em `strings.py`, em inglês.

## Fechamento

- Atualizar a especificação 0.1, §8.7: a saída vai para o console integrado.
- Registrar as decisões novas no §23 dos requisitos:
  - console em painel inferior com abas;
  - limite de 5 000 linhas;
  - `PYTHONUNBUFFERED`.
- Retirar de `docs/pendencias.md` os itens resolvidos:
  - janela atrás do Studio, se o `to_front` funcionar;
  - diálogo do sync sem rolagem;
  - `OSError` do uv;
  - fechar durante o sync.
- Adicionar a `docs/pendencias.md`:
  - redimensionar o painel;
  - copiar várias linhas;
  - clicar no traceback (tarefa 8).
