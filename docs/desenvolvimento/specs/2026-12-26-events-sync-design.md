# Eventos e métodos em sincronia (tarefa 12 da 0.4)

Requisitos: RF-013, RF-014, §10.1, §10.2. Aprovado em 2026-12-26.

## Objetivo

O formulário e o `.py` não se desencontram mais: renomear um componente ou um método mantém o app
funcionando, e o diff do `.py` mostra só o nome trocado.

## Abordagens de renomeação

- **Só o `def`:** deixa quebrados `self.save` e `self.on_save_click(...)`. Recusada.
- **Rename do language server (jedi):** alcança o projeto todo, mas depende do servidor estar no ar
  e muda arquivos que não estão na tela. Recusada; usos em outros arquivos ficam como pendência.
- **Nomes dentro da classe do formulário, com parso (escolhida):** exata, sem rede de segurança
  externa, e já é a biblioteca usada para inserir métodos.

## Renomear

- `plan_rename(text, class_name, names)` acha, só na classe do formulário e fora de classes
  aninhadas, os `def <nome>` e os `self.<nome>` (inclusive em f-strings). Comentários, textos,
  `other.save` e outras classes ficam de fora. Qualquer outro byte fica igual.
- Componente: troca `self.<componente>` e os métodos ligados a ele que têm o nome padrão
  (`on_<componente>_<evento>`) e existem no código. Método com outro nome fica como está.
- Método (**Rename…** na aba Events): troca o método no código e em todos os eventos do formulário
  que o usam.
- Sempre com confirmação, mostrando cada linha antes e depois. Componente: **Rename**, **Only in the
  form**, **Cancel**. Método: **Rename**, **Cancel**. Sem uso no código não há pergunta.
- Nome novo já usado na classe: aviso, e o código não muda (componente ainda pode mudar só no
  formulário).
- Arquivo aberto numa aba: uma edição só na aba, que o Ctrl+Z do editor desfaz. Fechado: grava no
  disco. O código muda antes do formulário, e o formulário é salvo junto.
- Undo/redo de uma renomeação no designer faz a mesma pergunta no sentido inverso; **Cancel** volta
  o formulário ao que era.
- Código ou formulário trocado enquanto a pergunta está aberta: nada é renomeado, e o Studio avisa.

## Aba Events

- O nome do método é um menu: os métodos da classe que podem receber o evento, **New method…**,
  **Rename…** e **Unbind**.
- Método que não existe no código: aviso ao lado do nome e botão **Create**. A checagem usa o texto
  da aba aberta ou o do disco, ao abrir o formulário, quando a janela do designer ganha o foco e
  depois de cada operação. Classe com outra base além da gerada: sem aviso.
- Método sem evento fica no código; ao desvincular, o Studio avisa que ele ficou.

## `on_close` do Form

- `return False` mantém a janela aberta; qualquer outro retorno fecha. `def` e `async def`.
- Erro no método: mostra o erro e mantém a janela; se a tentativa seguinte também der erro, fecha.
- Fechar de novo enquanto o método roda é ignorado. O Stop do Studio encerra o app depois de
  `CLOSE_GRACE`, mesmo recusado.
- `prevent_close` só é ligado quando há método vinculado.

## `on_focus` e `on_blur`

TextField, TextArea, Select e CheckBox. No Select, abrir e fechar o próprio menu não conta.

## Fora

Usos em outros arquivos e por `getattr`; `on_close` do Dialog; `self.close()` do Form; foco em
Button, Table e TabView. Tudo em `docs/pendencias.md`.
