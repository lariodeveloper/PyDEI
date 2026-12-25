# Editores do Object Inspector

Tarefa 3 do `TAREFAS04.md`. Requisitos: RF-007, §7.6. Data: 2026-12-25. Situação: aprovada em 2026-12-25.

## Objetivo

Editar cor, fonte e espaçamento sem decorar valores, e achar uma propriedade na lista, que ficou longa depois da tarefa 2.

## Desenho

Os campos de texto continuam, porque já aplicam, validam e mostram o erro sem perder o que foi digitado. Cada tipo ganha um editor ao lado.

- **Cor:** um botão com a cor atual, antes do campo. Ele abre um diálogo com as cores do tema, pelo nome, e uma paleta de cores fixas. As cores do tema são desenhadas com o tema do app, não com o do Studio. "Automatic" limpa a propriedade.
- **Fonte:** um botão depois do campo abre uma lista com busca. Cada fonte aparece escrita nela mesma, menos as de símbolos. As famílias vêm do DirectWrite (`fonts.py`), como no Flutter. No GDI, mais antigo, "Arial Black" é uma família, e o Flutter a desenharia com a fonte padrão, sem aviso.
- **Espaçamento:** um botão depois do campo abre quatro campos, um por lado. Quatro lados iguais viram um número só. Lados em zero não são gravados.
- **Busca:** um campo no topo da aba Properties filtra por nome da propriedade ou da categoria, e abre as categorias recolhidas. Continua valendo ao selecionar outro componente. Esc limpa. A paleta e o Inspector usam o mesmo campo (`SearchBox`).

Enquanto um diálogo está aberto, `state.typing` fica ligado: Delete não apaga o componente.

## Abordagens

- **A (escolhida): um botão ao lado do campo de texto.** Aproveita a lógica atual e aceita qualquer valor digitado.
- **B: trocar os campos por controles próprios.** Mais bonito, mas refaz a validação e tira a digitação livre.

Para achar propriedades: a busca, e não a aba Favorites do Lazarus, que pediria escolher e guardar as favoritas.

## Fora desta tarefa

Seletor de cor com matiz e saturação e aba Favorites: `docs/pendencias.md`.

## Testes

Lógica dos lados no `pydei.designer`; editores, diálogos e busca pelos controles gerados; conferência no Studio real, inclusive o tempo para abrir a lista de fontes.
