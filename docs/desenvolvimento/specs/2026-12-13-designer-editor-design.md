# Integração entre designer e editor: design

Tarefa 8 de `TAREFAS02.md` (RF-013, RF-014, requisitos §12 "integração com o sistema de eventos"). Branch `feature/designer-editor`.

## Intenção

O fluxo RAD do Delphi: no designer, o usuário cria o evento de um componente e cai direto no método, no editor, pronto para escrever o código. Hoje o botão "Create" do Inspector vincula o evento, salva o form e grava o método no `.py` em disco, mas o editor não fica sabendo. Se o `.py` está aberto com alterações não salvas, a próxima gravação do editor apaga o método, ou o usuário recebe um aviso de "arquivo alterado fora do editor". Esta tarefa liga as duas pontas sem perder código.

## Objetivos

- **Create no Inspector:** cria o método, se ainda não existir, e vincula o evento. Depois abre o `.py` do form numa aba fixa (não de prévia) na janela principal, traz essa janela para frente e seleciona o `pass` do corpo do método, para que o usuário já digite por cima.
- **Método que já existe:** só navega até ele, seleciona o nome do método no `def` e não altera nada.
- **Duplo clique num componente** na área de design: usa o evento padrão do componente, que é o primeiro da lista de eventos (`on_click` no Button, `on_change` no TextField, `on_load` no Form).
  - **Evento já vinculado:** navega até o método e o cria se ele sumiu do código.
  - **Evento não vinculado:** cria o método com o nome padrão (`default_handler_name`), síncrono, sem diálogo, como o Delphi.
  - **Componente sem eventos** (Column, Row, Text): o duplo clique não faz nada além de selecionar.
- **Evento vinculado no Inspector:** o botão mostra "Open" em vez de "Create" e navega até o método.
- **Quem vence quando o `.py` está aberto (RF-014):** o texto da aba.
  - O método entra no texto do editor como uma edição normal: só as linhas novas são inseridas.
  - A aba fica marcada como alterada, e o disco não muda.
  - O Ctrl+Z desfaz só a inserção.
  - O cursor, a rolagem e as dobras do resto do arquivo continuam como estavam.
- **`.py` fechado:** o método é gravado no disco como hoje (BOM e CRLF preservados, nenhum outro byte alterado), e o arquivo abre numa aba no método.
- **Ordem, que resolve a pendência "ligação do evento gravada mesmo se a edição do `.py` falhar":** primeiro o código, depois a ligação. Se o método não puder ser criado, aparece o erro e o form não muda:
  - classe não encontrada;
  - corpo da classe numa linha só;
  - arquivo que não é UTF-8;
  - `.py` inexistente.
- A lógica sobre texto fica em `pydei.designer`, sem Flet e com 100% de cobertura.

## Fora do escopo

- Renomear o método no código quando o usuário renomeia o componente ou troca o nome do handler no Inspector.
- Apagar métodos órfãos quando o evento é desvinculado.
- Desvincular um evento pelo Inspector (não existe hoje, e continua não existindo).
- Validar no Inspector se o método vinculado existe no código.
- O redesenho visual do Studio (ícones, logo, tema): é a tarefa 8.1, separada.

## Antiobjetivos

- Uma alteração não salva no editor é perdida ou sobrescrita.
- O designer grava no disco um `.py` que está aberto no editor.
- O form aponta para um método que não foi criado por causa de um erro.
- O cursor do usuário pula, ou o arquivo inteiro é substituído, quando o método já existe.

## Abordagens consideradas

- **Inserir só as linhas do método no editor (escolhida).** O `pydei.designer` calcula onde e o que inserir a partir do texto. O editor aplica isso como uma edição do Monaco que não marca a aba como salva. Preserva o desfazer, a posição e as dobras.
- **Trocar o texto inteiro da aba:** é mais simples, mas perde a rolagem e as dobras, junta o desfazer num passo só e pode mudar a aba inteira por diferença de fim de linha.
- **Salvar o editor antes de gravar no disco** (opção b, recusada pelo usuário): grava alterações que o usuário ainda não decidiu salvar.

## Design

### `pydei.designer.code`

A lógica atual do `ensure_method` vira funções sobre texto (`str`, com qualquer fim de linha):

- `plan_method(text, class_name, method_name, is_async) -> MethodInsert | None`
  - Retorna `None` se o método já existe na classe.
  - Lança `CodeEditError` nos mesmos casos de hoje: classe não encontrada, ou corpo da classe numa linha só.
  - `MethodInsert` traz:
    - `line`: a linha (base 1) em cujo início o texto é inserido; se for uma linha além da última, o texto vai no fim do documento;
    - `text`: o texto a inserir, com o fim de linha do arquivo.
- `find_method(text, class_name, method_name) -> (linha, coluna) | None`: onde está o nome de um método existente. O Studio usa essa posição para selecionar o nome, ou o `pass` da linha seguinte quando o método acabou de ser criado.
- `ensure_method(path, ...)` continua com a mesma assinatura e o mesmo comportamento para arquivos em disco. Por dentro, usa `plan_method`. Os testes atuais continuam valendo.

Quando o arquivo não termina com quebra de linha, o texto a inserir começa com uma, como hoje.

### Editor (ponte do Monaco)

- Mensagem nova `insert(uri, line, text)`. Aplica a inserção com `pushEditOperations` no início da linha, ou no fim do documento se `line` passar da última. Não chama `markSaved`, então a aba vira alterada pelo evento de mudança normal.
- O texto chega com o fim de linha do arquivo. O Monaco normaliza a inserção para o fim de linha do model.
- `reveal` (tarefa 7) seleciona o `pass` ou o nome do método, a partir de `find_method`.

### Studio

- **Um ponto único para o fluxo:** `Studio.open_event_method(node_id, event, method_name, is_async)`.
  1. Acha o `.py` e a classe do form: `user_path` e `user_class_name`.
  2. **Aba aberta:** lê o texto da aba (`get_text`); se o método falta, aplica `plan_method` e manda `insert`.
  3. **Aba fechada:** usa `ensure_method` no disco.
  4. Um `CodeEditError` ou `OSError` mostra o erro e para, sem gravar a ligação.
  5. Se a ligação mudou, vincula o evento e salva o form (`state.apply(ops.set_event)` + `state.save()`).
  6. Abre o `.py` numa aba fixa e faz o `reveal`: o `pass` quando o método foi criado agora, o nome do método quando ele já existia.
  7. Traz a janela principal para frente.
- **`StudioState.create_event_handler`** passa a fazer só a parte que não depende de Flet nem do editor. O teste `test_create_event_handler_keeps_binding_when_code_edit_fails` é invertido: a ligação não é gravada quando a edição falha.
- **Inspector:**
  - "Create" abre o diálogo de nome e sync/async, como hoje, e chama o fluxo.
  - "Open" (evento já vinculado) chama o fluxo com o nome vinculado.
- **Área de design:** o componente ganha `on_double_tap`, que chama o fluxo com o evento padrão. Se o evento já está vinculado, usa o nome vinculado; senão, usa o nome padrão, síncrono.
- **Strings novas em `strings.py`:** "Open".

## Testes que provam o "pronto quando"

Nenhuma combinação de edições perde código:

1. **Aba aberta com alterações:** o método entra no texto do editor, o disco não muda e as alterações do usuário continuam no texto.
2. **Aba aberta sem alterações:** o método entra no texto, a aba fica alterada e o disco não muda.
3. **Aba fechada:** o disco ganha o método, e a aba abre com ele.
4. **Método só no texto da aba (não salvo):** só navega, sem inserir de novo nem gravar.
5. **Método só no disco, mas apagado na aba:** a aba vence, e o método é inserido de novo no texto.
6. **Classe não encontrada:** erro, e o form sem a ligação e sem ser salvo.
7. **Inserir e depois salvar o editor:** o disco fica com as alterações do usuário mais o método.
8. **`plan_method`:**
   - texto com CRLF, BOM e arquivo sem quebra de linha final;
   - comentários indentados no fim da classe;
   - a posição devolvida por `find_method`;
   - `ensure_method` continua byte a byte igual.

## Deixado para quem constrói

- Onde mora o código do fluxo, em `window.py` ou num módulo pequeno, desde que haja um ponto único chamado pelo Inspector e pela área de design.
- Como testar o fluxo do Studio sem janela: um editor falso, como em `test_editor_area.py`.
- **Atraso de toque:** com `on_tap` e `on_double_tap` no mesmo `GestureDetector`, o Flutter espera um pouco antes de entregar o toque simples. Se a seleção ficar lenta demais, vale registrar em `pendencias.md`.
