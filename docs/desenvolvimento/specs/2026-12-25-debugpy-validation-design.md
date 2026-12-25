# Validação técnica do debugpy

Tarefa 1 do `TAREFAS03.md`. Requisitos: RF-018, §10.3, §13.2. Data: 2026-12-25. Situação: aprovada em 2026-12-25.

## Objetivo

Antes de construir o debugger, confirmar que o debugpy depura um app Flet do PyDEI e decidir como o Studio o usa. O resultado é uma decisão, não código de produto. Os protótipos ficaram em `spikes/debugpy/`, que não é versionado; por isso as evidências estão aqui.

## Como foi testado

debugpy 1.8.23, Windows 11, Flet 1.1.4, Python 3.14 e 3.12. Um app com o formulário do `examples/notes`, numa pasta com espaço e acento (`Café App`), com eventos `def` e `async def`, `on_load` e erros propositais. Um cliente DAP mínimo, em Python, controlou o debugger. Os cliques foram enviados à janela real do app.

## Resultados

| Pergunta | Resultado |
|---|---|
| Breakpoint em `on_load`, `def` e `async def` | Para nos três, no 3.14 e no 3.12. No `on_load`, a janela pode ainda não ter aparecido. |
| Passo a passo | Step over, into e out funcionam. O step sobre um `await` para na linha seguinte, no mesmo método. Passar do fim do evento devolve o controle ao app, sem entrar no Flet. |
| Pausa de 5 minutos | O app volta ao normal, em `def` e em `async def`. O `flet.exe` não se desconecta. |
| Janela durante a pausa | Continua desenhada, mas os eventos não são atendidos. Os cliques ficam na fila e são entregues ao continuar. |
| Pausar só a thread do evento | Num evento `def`, retomar só a `MainThread` (`continue` com `singleThread`) deixa a janela viva com o evento pausado. Num `async def` não dá, porque ele roda na própria thread da interface. |
| Tempo de abertura (RNF-006: 5 s) | 3.14: de 2,0 s para 2,5 a 3,2 s. 3.12: de 1,9 s para 2,7 a 3,3 s. Na primeira vez, sem os `.pyc`, 3,1 s. As primeiras execuções, logo depois de instalar o debugpy, levaram de 5 a 9 s, inclusive com outra carga na máquina; não se repetiu. |
| Código pesado em Python | Sem diferença mensurável num laço de 3 milhões de voltas, com um breakpoint em outra linha do mesmo arquivo. |
| Caminhos | Espaço, acento e maiúsculas diferentes funcionam. O debugpy devolve o caminho com a grafia do disco. |
| Pausar o app ocioso | O pedido fica pendente e para no próximo código do usuário, isto é, no próximo evento. |
| Breakpoint com o app em execução | Vale na hora. |
| Linha que não executa | O debugpy aceita e **move** o breakpoint para uma linha executável próxima, e devolve a linha nova. Na linha de um `def` ou `class`, ele para quando o arquivo é importado. |
| Stop | `taskkill /T`, como hoje, encerra o app, o `flet.exe` e o adaptador, inclusive em pausa. Nada sobra. |
| Queda do Studio em pausa | O app continua congelado se o cliente some sem o pedido `disconnect`. |
| Memória | Cerca de 40 MB a mais, em mais dois processos Python (o adaptador). |
| Python do Studio diferente do Python do projeto | O debugpy instalado para o 3.14 depura um app em 3.12: ele usa a versão em Python puro das partes compiladas. |

### Exceções

O runtime captura todo erro de evento, então o filtro `uncaught` não para neles. O filtro certo é o `userUnhandled` ("saiu do código do usuário"):

| Filtro | Erro em `def` | Erro em `async def` | Erro tratado pelo usuário |
|---|---|---|---|
| `uncaught` | não para | não para | não para |
| `userUnhandled` | para na linha | para na linha, **só com a regra abaixo** | não para |
| `raised` | para na linha | para na linha | para |

**A regra:** o debugpy separa o código do usuário das bibliotecas pela pasta `site-packages`. No nosso workspace, o `pydei-runtime` é instalado em modo editável, fora dela, e era tratado como código do usuário. Isso escondia o erro do `async def` e enchia a pilha com métodos do runtime. A opção `rules` do `attach`, com as pastas do `pydei-runtime` e do `pydei-core` marcadas como `include: false`, resolve os dois casos. Não é preciso mudar o runtime.

Depois da parada, continuar segue como hoje: aviso na janela e traceback no console.

### Variáveis

- As locais aparecem com nome, tipo e valor, e os objetos se expandem.
- Um componente aparece como `<pydei.runtime.components.TextField object at 0x…>`, e os filhos são detalhes internos (`control`, `_spec`, `_values`). A tarefa 5 precisa torná-lo legível.
- `self.note_field.value` pode ser avaliado durante a pausa.

## Licença

O debugpy é MIT, mas embute o `pydevd`, que é **EPL-1.0**. A EPL é um copyleft fraco: quem altera o `pydevd` precisa publicar as alterações dele, e quem o distribui precisa incluir o texto da licença e dizer onde está o código-fonte. O código que apenas o usa não muda de licença.

A §2.6 dos requisitos prefere licenças permissivas, admite avaliar a LGPL, que é mais exigente, e não cita a EPL. O debugpy ficaria **só no Studio**, sem alterações, e nunca nos apps gerados, que continuam sem nenhuma obrigação nova.

Não há alternativa equivalente: o `pdb` não tem protocolo para uma IDE e não pausa uma thread de fora, e escrever um debugger próprio seria um projeto à parte.

## Abordagens

- **A (escolhida): executar o app pela pasta do debugpy do Studio.** `python <pasta do debugpy> --listen 127.0.0.1:<porta> --wait-for-client src/main.py`, com o Python do projeto. O Studio se conecta à porta.
  - A favor: o `AppRunner` e o console não mudam, só o comando. Nada é instalado no projeto do usuário, e o app não enxerga os pacotes do Studio (conferido no `sys.path`).
  - Contra: o Studio precisa escolher uma porta livre.
- **B: o Studio abre o adaptador e pede `launch`.** É o caminho do VS Code. A saída do app viria por mensagens do debugger, e o console teria dois caminhos diferentes. Não foi testada.
- **C: instalar o debugpy no `.venv` do projeto.** Garante a versão compilada certa, mas acrescenta uma dependência de desenvolvimento ao projeto do usuário, que o PyDEI promete manter limpo.

## Decisões

1. Abordagem **A**, com o `debugpy` como dependência do `pydei-studio`.
2. Aceitar a EPL-1.0 do `pydevd` como exceção registrada na §2.6, só no Studio, sem alterações, com o aviso em `THIRD_PARTY_LICENSES.md`.
3. O RNF-014 (Python puro) não se aplica: ele trata das ferramentas de análise e existe para evitar o Node.js. O debugpy não usa Node.js.
4. Numa pausa, **o app inteiro para**, em `def` e em `async def`. É o comportamento comum dos debuggers e igual nos dois casos. Manter a janela viva só no `def` deixaria outros eventos mudarem os dados durante o passo a passo.
5. Parada em exceções pelo `userUnhandled`, com `rules` para o runtime e o core.
6. Cliente DAP próprio. O do protótipo tem cerca de 50 linhas.

## O que muda nas tarefas 2 a 6

| Tarefa | Ajuste |
|---|---|
| 2 | O cliente usa o `AppRunner` com outro comando. Inclui `rules`, porta livre, `PYDEVD_DISABLE_FILE_VALIDATION=1` (evita um aviso no console) e tentativas curtas de conexão: as longas somavam até 2 s à abertura. O fim do app é decidido pelo processo, não pelas mensagens. |
| 3 | A marca precisa se mover para a linha que o debugger devolver. A "marca de linha recusada" sai. |
| 4 | O Pause precisa de um estado "pausa pedida", porque só para no próximo evento. O Continue entrega os cliques feitos na janela durante a pausa: avisar na barra de status que o app está parado. |
| 5 | Sem lista de threads. Componentes legíveis pelo `__repr__` do runtime ou por uma regra no Studio, a decidir na tarefa. |
| 6 | Fica menor: o runtime não muda. "Parar em toda exceção" (`raised`) sai quase de graça. |

## Não verificado

- O debugpy com o Python embutido do Studio instalado (0.5).
- Apps que criam outros processos Python.
