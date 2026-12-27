# Menu, barra de ferramentas, atalhos e menu de contexto (tarefa 26 da 0.4, RF-011)

Aprovado em 2026-12-27, com submenu também no menu de contexto.

## Objetivo

O mesmo método roda pelo menu, pela barra, pelo atalho e pelo menu de contexto. O menu do formulário principal continua no lugar quando a tela do FormView troca.

## Abordagens

1. **Itens como componentes, cada um ligado ao método (escolhida).** A árvore, o Inspector, o desfazer, o copiar e colar e a criação de métodos já servem para eles. O custo é repetir texto e ícone, e desabilitar o comando em cada lugar.
2. **Ação única, como o TActionList do Delphi.** Um componente guarda texto, ícone, atalho e método, e os outros apontam para ele. É mais um conceito para aprender. Pode entrar depois sem quebrar projetos.
3. **O menu como uma lista numa propriedade, com um editor próprio.** Os itens não teriam eventos nem nome, e o editor teria de ser feito do zero.

## Componentes (categoria Menus)

| Componente | Onde fica | O que tem |
|---|---|---|
| MenuBar | Só no Form, sempre no começo | Menu |
| Menu | MenuBar, Menu, ContextMenu | `text`, `icon`, `disabled`, `visible`; Menu, MenuItem, Separator |
| MenuItem | Menu, ContextMenu | `text`, `icon`, `shortcut`, `checked`, `disabled`, `visible`; `on_click` |
| Separator | Menu, ContextMenu, ToolBar | `visible` |
| ContextMenu | Form ou Dialog; só aparece na árvore | Menu, MenuItem, Separator |
| ToolBar | Qualquer container | Como a Row. Os botões nela não têm fundo |

- O Button ganha `icon` e `shortcut`. Sem texto, mostra só o ícone.
- Layouts, Label, Button, Image, FormView, Table e ToolBar ganham `context_menu`, o nome de um ContextMenu do formulário. Os campos mantêm o menu do sistema (copiar e colar).
- As barras (MenuBar e ToolBar) que são os primeiros filhos do Form encostam nas bordas da janela. O resto do formulário mantém a margem.
- O MenuBar e o ContextMenu soltos em qualquer lugar vão para o Form. Um MenuBar novo já vem com um Menu, e cada Menu ou ContextMenu, com um item.
- Tab, Menu, MenuItem e Separator não estão na paleta: entram pelo menu do botão direito.

## Tipos de propriedade

- **Shortcut:** um texto como `Ctrl+N`, sempre na ordem Ctrl, Alt, Shift. Ctrl e Alt juntos não valem: são o AltGr, que escreve caracteres no teclado brasileiro.
- **IconName:** o nome de um ícone do Material em minúsculas. Um nome que não existe aparece como interrogação.
- **MenuName:** o nome de um ContextMenu do formulário. Renomear o menu muda a referência; apagar o menu a limpa.

## Atalhos

- Letras e números precisam de Ctrl ou Alt. F1 a F12 valem sozinhos. Insert e Delete não aceitam Ctrl, Alt nem Shift, e só valem com o foco numa Table.
- São recusados Ctrl+A, C, V, X, Y e Z e Alt+F4.
- A ordem é: as telas à vista, o formulário em volta, e só o diálogo quando há um aberto.
- Um componente desabilitado ou escondido não atende ao atalho.
- O Esc que fecha um menu não clica no botão cancelar.

## Menu de contexto

O ContextMenu do Flet não tem submenu. O do PyDEI é um AlertDialog sem fundo, posicionado no ponto do clique, com os mesmos itens do menu principal. Assim ele aparece também sobre um diálogo, e o clique fora ou o Esc fecham. Perto da borda da janela ele muda de lado. Na Table, o botão direito seleciona a linha antes de abrir, e o foco volta para ela.

## Fora do escopo

A ação única, abrir o menu com Alt ou F10 (o Flet não dá foco ao menu pelo código) e ver os itens abertos na área de design.
