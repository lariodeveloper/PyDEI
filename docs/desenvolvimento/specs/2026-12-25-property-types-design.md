# Tipos de propriedade e propriedades comuns

Tarefa 2 do `TAREFAS04.md`. Requisitos: RF-007, RF-011, RF-024. Data: 2026-12-25. Situação: aprovada em 2026-12-25.

## Objetivo

O Core e o runtime passam a aceitar tamanho, espaçamento, aparência, tipografia e acessibilidade. O Inspector edita essas propriedades em campos simples; os editores próprios são a tarefa 3.

## Propriedades

| Propriedade | Onde | Padrão |
|---|---|---|
| `width`, `height`, `min_width`, `min_height`, `max_width`, `max_height` | todos, menos Form | automático |
| `margin` | todos, menos Form | 0 |
| `visible` | todos, menos Form | ligado |
| `tooltip` | todos, menos Form | vazio |
| `bgcolor` | todos | automático |
| `padding`, `border_radius` | todos, menos Form | 0 em Column, Row e Label; automático em Button e TextField |
| `disabled` | novo em Column e Row | desligado |
| `color`, `font_family`, `italic` | Label, Button e TextField | automático, vazio, desligado |
| `size`, `bold` | novos em Button e TextField | automático, desligado |
| `text_align` | Label e TextField | `start` |
| `max_lines` | Label | automático |
| `read_only`, `max_length` | TextField | desligado, automático |
| `autofocus` | Button e TextField | desligado |
| `semantics_label` | Label, Button e TextField | vazio |
| `min_width`, `min_height`, `resizable`, `maximized` | Form | automático, automático, ligado, desligado |

## Tipos

- **Automático:** uma propriedade cujo padrão é `None` aceita `None`.
- **Cor:** `#RRGGBB` ou um papel do tema (`primary`, `on_surface`…), da lista `COLOR_ROLES`. O papel acompanha o tema claro e o escuro. Nomes como `red` são recusados.
- **Espaçamento:** um inteiro para os quatro lados ou um objeto com `left`, `top`, `right` e `bottom`; lado omitido é 0. Uma lista de quatro números seria ambígua: a ordem do CSS não é a do Flet.
- As propriedades numéricas novas recusam valores negativos.

## Formato

- `schema_version` continua 1. A 0.3 abre um arquivo novo com avisos e preserva o que não conhece.
- Os formulários existentes ficam idênticos byte a byte, porque só o que difere do padrão é gravado.
- Os lados de um espaçamento são gravados sempre na mesma ordem.
- O JSON Schema publicado não muda: ele descreve `props` como um objeto aberto. Os valores são conferidos pelo `validate`.

## Runtime

- `build_control` devolve o controle e o `Container` em volta dele. O `Container` recebe tamanho, margem, `expand`, `visible` e `tooltip` de todos os componentes, e o fundo, o *padding* e o raio de Column, Row e Label. Existe sempre, porque o código do usuário pode definir um fundo com o app aberto. Isso muda a decisão 7 da validação (tarefa 1).
- `.control` continua sendo o controle do Flet de cada componente.
- No Button, o `ButtonStyle` substitui o estilo de texto inteiro do Flutter; por isso, ao mudar uma parte, as outras recebem os valores padrão do Material.
- O rótulo acessível é o do `Text` no Label e no Button. No TextField, é um `MergeSemantics` com `Semantics`; só o `Semantics` não chega ao leitor de tela.

## Designer

- Um componente com `visible` desligado aparece esmaecido.
- O `disabled` de um container é desenhado nos componentes de dentro, para não impedir a seleção e o arrasto.
- `autofocus` e `tooltip` não têm efeito na área de design.
- No Inspector, automático é o campo vazio, e o espaçamento é escrito como `8` ou `left 8, top 4`.

## Evidências

Protótipos em `spikes/components/` (não versionados), Flet 1.1.4. Com o `Container` em volta de tudo, a imagem ficou idêntica nos cinco layouts da tarefa 1 e com largura, altura, margem, `expand` e `stretch`. Voltar uma propriedade para automático devolve a imagem original. O rótulo do TextField foi conferido no depurador de semântica do Flutter, não num leitor de tela.

## Comparação com o Delphi e o Lazarus

Feita a pedido do dono, pela referência do `DelphiVCL4Python` e por resumos de busca do manual da Embarcadero e do Lazarus. Vieram dela `tooltip`, `disabled` nos containers, `text_align`, `italic`, `max_lines`, `read_only`, `max_length`, `autofocus` e as propriedades da janela. O que ficou para depois está em `docs/pendencias.md`.

## Limites

- Numa Column com `stretch`, `width` e `max_width` do filho são ignorados: o Flutter dá ao filho a largura inteira.
- Com `max_length`, o Flet mostra um contador embaixo do campo.
- Um Label dentro de um container desabilitado não muda de cor.

## Fora desta tarefa

- Listas: tarefa 7, com o formato decidido junto com o Select.
- Colunas ocupadas no Grid e posição no Stack: tarefa 8.

## Testes

Core e designer em TDD, com 100% de cobertura; runtime e área de design pelos controles gerados; o guia continua conferido por teste. No fim, um app com cor, margem, tamanho e rótulo é executado e comparado com o designer.
