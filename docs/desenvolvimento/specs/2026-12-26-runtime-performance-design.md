# Desempenho das aplicações geradas

Tarefa 16 do `TAREFAS04.md`, primeira parte. Requisito novo: RNF-019.

## Por quê

Depois de cada evento, o Flet compara a página inteira para descobrir o que mudou. Uma aplicação gerada pelo PyDEI herda isso e ainda tem uma caixa em volta de cada componente e eventos próprios (teclado, rolagem da tabela). Uma aplicação feita na IDE não pode ser mais lenta que a mesma feita à mão.

## Medidas

A mesma tela com 200 componentes, em janela real, na mesma máquina. Mediana em ms, até o Python terminar.

| Ação | Flet puro | PyDEI antes | PyDEI depois |
|---|---|---|---|
| Evento que não muda nada | 2,8 | 5,8 | 0,6 |
| Mudar um texto num método `def` | 2,8 | 0,9 | 1,0 |
| Mudar 60 textos | 3,5 | 9,4 | 3,5 |
| Mudar pelo `.control` | 2,8 | 7,6 | 0,6 |
| Tecla na janela | sem evento | 5,5 | 0,4 |
| Rolagem de uma tabela de 1000 linhas | sem evento | 63 | 0,5 |
| Abrir, desde o início do Python | 2,1 a 2,2 s | +0,4 s | +0,1 s |

Preencher uma tabela de 1000 linhas e vê-la na tela: 0,23 a 0,26 s com `ft.DataTable`, 0,33 s com a `Table`. A diferença é o clique em cada linha e o corte com reticências, que o exemplo em Flet não tem.

## Decisões

- **A arquitetura fica.** O caso comum já era mais rápido, porque atribuir uma propriedade atualiza só aquele controle. As perdas eram pontuais.
- **Atualização automática desligada** em `run()`. O runtime já sabe o que mudou.
- **`.control` e `page` continuam funcionando sem `update()`** dentro de um método de evento: ler um deles o marca, e ele é atualizado no fim do método. Fora daí (uma variável guardada, uma função entregue ao Flet), é preciso chamar `update()`. Está no guia.
- **Agrupamento:** o que muda junto vai junto, uma vez por controle.
- **Sem Pydantic no Core.** Importá-lo levava de 0,15 a 0,24 s em toda aplicação. O formato do arquivo não muda. A leitura diz onde está o erro e recusa mais de 100 níveis.
- Comparar a página uma vez quando muita coisa muda foi testado e descartado: 60 atualizações separadas (4,9 ms) custam menos que uma comparação da página (8,4 ms no Flet puro).

## Testes

`test_performance.py` usa uma sessão real do Flet sem janela e confere **quais controles foram comparados**, não o tempo. Por isso vale no GitHub. Um dos testes atribui todas as propriedades de todos os componentes e confere que nada ficou sem enviar.
