# Telas na mesma janela

Tarefa 25 do `TAREFAS04.md`. Aprovada em 2026-12-27, com as quatro pendências propostas incluídas.

## FormView

- Componente de **Layouts**: a área onde outro formulário aparece. A janela principal fica, com a navegação, e só a área troca.
- A tela é um `Form` comum. Dela, a janela não usa o título, o tamanho nem o "maximizado". O `bgcolor` pinta a área.
- `self.screen.form = Customers()` mostra a tela; `None` esvazia a área. Um Dialog, uma classe no lugar do objeto e um formulário dentro de si mesmo são erros claros.
- **Quem guarda o objeto decide.** Um que o código guarda volta como a pessoa deixou; um novo começa do zero.
- Um formulário fica num lugar só: colocá-lo em outra área o tira da primeira.
- `parent_form` é o formulário em volta, ou `None`. `close()` numa tela a tira da área.

## Tela escolhida no designer

- A propriedade `form` tem o nome de um formulário da mesma pasta. O Inspector lista os que servem.
- O runtime importa o módulo dela e a cria quando a área aparece pela primeira vez. Numa aba fechada, só ao abrir a aba: **uma tela em cada aba** é um FormView em cada Tab.
- O que o código põe na área vale mais que ela. Se a criação falha, o erro vai para o Console e a área fica vazia.
- Renomear um formulário muda também as áreas que o mostram, com o formulário aberto no designer salvo antes.

## Eventos

| | |
|---|---|
| `on_load` | uma vez para cada objeto, quando aparece |
| `on_show` | novo. A cada vez que aparece, depois do `on_load`: ao trocar de tela, de aba ou de `visible`. Também na janela principal, uma vez |
| `on_close` | quando a janela vai fechar |

- Os eventos de uma tela esperam terminar o `on_load` e o `on_show` do formulário em volta, que pode preparar o que ela usa.
- **Fechar a janela** pergunta às telas à vista, depois às que o código guarda e, por fim, ao formulário principal. A que responde `False` aparece na área, para a pessoa ver qual é. Uma tela que o código não guardou, ou que saiu com `close()`, não é perguntada.
- A janela só passa a perguntar quando um formulário com `on_close` aparece. Sem isso, ela fecha mesmo com o código travado.

## Teclas

O Enter e o Esc clicam o botão `default` ou `cancel` da tela e, se ela não tiver, o do formulário em volta. O Enter num campo começa pelo formulário do campo.

## Designer e Preview

O canvas mostra a área com o nome dela e o da tela. O Preview mostra a tela escolhida, sem o código.

## Alternativas descartadas

- **Trocar o formulário inteiro da janela:** cada tela repetiria a navegação.
- **Um tipo de raiz novo para telas:** mais um conceito, sem ganho.
- **Propriedade para manter ou refazer a tela:** guardar ou não o objeto já diz isso.
