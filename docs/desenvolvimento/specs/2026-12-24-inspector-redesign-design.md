# Redesenho do inspetor (tarefa 13.4)

Tarefa 13.4 de `TAREFAS02.md`. Proposta: `propostas/2026-12-24-redesign/object_inspector.png`. Desenho aprovado pelo usuário em 24/12/2026.

## Intenção

Achar uma propriedade pela categoria, ver o que foi alterado e voltar ao padrão com um clique.

## Abordagens

- **A:** nome à esquerda e valor à direita, em linhas de 30 px. Mais compacta.
- **B, escolhida pelo usuário:** nome em cima e campo embaixo, como na proposta.

## Desenho

- **Cabeçalho:** ícone, nome e tipo do componente.
- **Categorias recolhíveis:** General, Layout, Typography e Behavior, nessa ordem; as vazias não aparecem. A categoria de cada propriedade é um campo novo do `PropSpec`, no Core. Recolher vale até fechar o Studio.
- **Editor por tipo:** texto, número com − e +, interruptor e lista. Sim/não ocupa uma linha só, e números vizinhos (largura e altura) dividem a linha, como na proposta.
- **Alterada:** o nome fica em negrito e aparece o botão que restaura o padrão.
- **Nomes como no código** (`horizontal_alignment`), porque é assim que se escreve no Python.
- **Foco:** enquanto o componente selecionado é o mesmo, os editores são atualizados, não recriados. O Tab segue para o próximo campo, e um texto ainda não aplicado não se perde.
- **Texto inválido:** o erro aparece no campo, e o valor do form não muda.
- **Eventos:** funcionam como antes, em linhas mais compactas.

### `expand` no canvas

O `Draggable` do Flet ignora `expand`, então cada componente fica dentro de um `Container(expand=...)`. O canvas só o aplica onde o Flutter aceita: num container com espaço limitado, sem `scroll` nem `wrap`. Fora disso o app mostraria uma caixa cinza, e no canvas o componente fica no tamanho natural para continuar editável.

### Foco no canvas

O Tab do inspetor pulava para os componentes do canvas, e como o canvas é refeito a cada edição, o foco voltava ao campo anterior. Agora os componentes do canvas não recebem foco. O Button não tem essa opção no Flet: ele é desenhado desabilitado, com as cores do estado normal.

## Fora do escopo

Propriedades de aparência e seus editores (0.4), "Live preview" e representação em código.
