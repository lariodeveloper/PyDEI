# Componentes simples (tarefa 7 da 0.4)

Requisitos: RF-011. Aprovado pelo dono em 2026-12-26.

## Objetivo

Fazer um formulário de cadastro: texto longo, sim ou não, escolha numa lista e imagem.

## Componentes

| Componente | Controle do Flet | Propriedades próprias | Evento |
|---|---|---|---|
| TextArea | `TextField(multiline=True)` | `value`, `label`, `hint`, `lines`, `read_only`, `max_length`, `text_align`, `autofocus` | `on_change` |
| CheckBox | `Checkbox` | `value`, `label`, `autofocus` | `on_change` |
| Select | `DropdownM2` | `options`, `value`, `label`, `hint`, `autofocus` | `on_change` |
| Image | `Image` | `src`, `fit`, `semantics_label` | — |

Os quatro têm as propriedades comuns; os três primeiros, também as de texto e `disabled`. `event.data` traz o valor novo: texto, ou `True`/`False` no CheckBox.

## Decisões

- **TextArea é um componente próprio.** Nele o Enter quebra a linha, e `on_submit` e `password` não fazem sentido.
- **`lines` é a altura inicial;** o campo cresce com o texto. Com `height`, ou com `expand` numa Column, ele ocupa a altura toda.
- **As opções do Select são só texto.** `value` é uma delas ou `None`. No código, atribuir outro valor é `ValueError`, e trocar as opções limpa um valor que sumiu. No arquivo, um valor fora das opções é um aviso, e nada aparece escolhido.
- **Tipo `Options` no registro:** textos diferentes, sem quebra de linha. No código é uma tupla: um `append` dá erro em vez de não atualizar a tela.
- **Select usa o `DropdownM2`, não o `Dropdown`.** Muda o que a tarefa 1 tinha decidido. O `DropdownM2` mostra o foco do teclado e o devolve depois da escolha, aceita `autofocus` e, com um `Container` de 300 em volta, tem a mesma largura do TextField em qualquer container. O `Dropdown` só preenche a largura com `expand`, o que exigiria uma regra para cada container.
- **Image:** `src` é um caminho dentro de `src/assets`. O código também pode usar um caminho completo ou uma URL. Sem `src`, nada aparece. Um arquivo que falta deixa o espaço vazio, e o erro vai para o Console.
- **Texto alternativo:** `semantics_label`, como nos outros. Sem ele, o leitor de tela ignora a imagem.
- **Radio, Switch e Slider** continuam fora da 1.0.

- **Correção junto:** um container com `border_radius` 0 cortava o rótulo de um campo encostado na borda. Agora 0 não define canto nenhum no Flet.

## Inspector

- `options`: um botão com a quantidade abre uma caixa com uma opção por linha. Linhas vazias saem; repetidas são recusadas na própria caixa.
- `value` do Select: uma lista com as opções. Com vários componentes selecionados, é um campo de texto.
- `src`: um campo e um botão que lista as imagens de `src/assets`, com miniatura. **Add image…** copia um arquivo para a pasta. Se o nome já existe, a cópia ganha um número (`photo-2.png`).

## Área de design

- **Só arquivos de `src/assets` são abertos.** URLs, caminhos completos e `..` mostram um ícone com o nome, sem tocar na rede nem no disco: abrir o projeto de outra pessoa não pode acessar nada.
- Image sem arquivo mostra o mesmo ícone, para poder ser vista e selecionada.
- Nenhum dos quatro recebe o foco. O CheckBox é desligado e desenhado com as cores de ligado; o Select fica sem opções ou, com um valor escolhido, é desenhado como um campo de texto com a seta.

## Limites

- O rótulo longo de um CheckBox não quebra a linha e passa da borda (o Flet põe a caixa e o texto numa linha sem limite). A saída é um Label ao lado.
- Com `disabled`, o rótulo do CheckBox mantém a cor; só a caixa fica cinza.
- Trocar o arquivo de uma imagem no disco, com o mesmo nome, só aparece depois de reabrir o Studio.
- Mudar `expand` de um TextArea pelo código não muda como ele ocupa a altura.

## Testes

Registro, validação e operações sem Flet; controles gerados no runtime e na área de design; Inspector e caixas de escolha. No Studio real, um cadastro com os quatro, em que o código lê e muda os valores.
