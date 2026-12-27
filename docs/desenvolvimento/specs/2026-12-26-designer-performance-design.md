# Desempenho do designer e testes de interface

Tarefa 16 do `TAREFAS04.md`, segunda parte. RNF-002 e RNF-003. Aprovado em 26/12/2026.

## Por quê

Cada mudança redesenhava o formulário inteiro e a árvore. Com 200 componentes, um clique enviava 300 KB à janela, e os cerca de 150 avisos de tamanho que voltavam faziam o Flet comparar a janela toda, um por um. O Studio ficava segundos sem responder.

## Medidas

200 componentes, projeto com 20 formulários, Studio real, mesma máquina.

| Ação | Antes | Depois | Meta |
|---|---|---|---|
| Maior travamento durante o arrasto | 56 ms por movimento, no mínimo | 16 ms | 50 ms |
| Selecionar, até a janela responder | 740 a 920 ms | 50 ms | sem meta própria |
| Mudar uma propriedade | não medido | 24 ms | sem meta própria |
| Mudar de lugar | 640 ms | 64 ms | sem meta própria |
| Travamento depois de um clique | cerca de 9 s | nenhum | sem meta própria |
| Abrir o projeto, da escolha ao formulário desenhado | não medido assim | 2,6 s | 3 s |

## Decisões

- **Um lugar fixo por componente.** Um contêiner isolado por id, que fica quando o componente muda. O corpo (o componente do app) e o que vai por cima (contorno, alças, nome) são redesenhados em separado, quando muda algo do que dependem.
- **Contêineres são alterados no lugar**, com a nova lista de filhos. `TabView` e `Dialog` ainda são refeitos quando uma propriedade deles muda.
- **A árvore** guarda as linhas e troca só as que mudaram. **O título** só atualiza a janela quando muda.
- Alternativa descartada: só isolar o desenho. Resolveria o arrasto, mas cada clique ainda refaria tudo.

## Testes

- **Sem janela, em todo PR:** contam o que foi comparado e enviado, e comparam sequências aleatórias de operações, com desfazer e refazer, com o desenho feito do zero. Também conferem que nada ficou sem enviar.
- **Com janela real, num job próprio do CI:** abrir o projeto de 20 formulários, arrastar um `Label` com o mouse e executar um app gerado. No CI os limites são maiores, porque as máquinas são lentas. Na máquina de desenvolvimento só rodam com `PYDEI_UI_TESTS=1`, porque movem o mouse.
- **`flet test` recusado:** funciona no runner, mas leva 5 minutos, exige o Flutter SDK e testa um app empacotado de uma janela. O Studio tem duas.
