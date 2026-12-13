# Editor com abas: design

Tarefa 6 de `TAREFAS02.md`. Requisito: RF-015 (editor de código), exceto a busca (tarefa 7). Parte da tarefa 5 (Studio em duas janelas, Explorer, visualizador somente leitura) e prepara as tarefas 8 (integração designer ↔ editor) e 9 a 12 (language server).

## Intenção

Hoje a área central da janela principal mostra um arquivo por vez, somente leitura. A partir da 0.2 o PyDEI é usado para escrever apps de teste: é preciso editar e salvar vários arquivos do projeto (`models/`, `services/`, o `.py` dos formulários) sem sair do Studio, com o comportamento de abas que quem usa o VS Code já conhece.

## Objetivos

- Abas na área central da janela principal, com aba de prévia (decisão do dono):
  - um clique no Explorer abre o arquivo na aba de prévia (título em itálico), que o próximo clique reaproveita;
  - a aba vira fixa quando o texto é editado ou quando se clica duas vezes nela.
- Editar com o Monaco: destaque de sintaxe e indentação automática nativos; desfazer, cursor e rolagem guardados por aba.
- `●` na aba com alterações não salvas; `×` e Ctrl+W fecham a aba.
- Ctrl+S salva a aba ativa; File → Save e Save All.
- O Run salva tudo antes de executar: o form aberto, como hoje, e as abas alteradas.
- Fechar uma aba alterada pergunta Save / Don't Save / Cancel. Fechar o Studio pergunta o mesmo, listando as abas e o form alterados. Isso resolve a pendência da 0.1 "Alterações não salvas: só descartar?".
- Preservar o arquivo: a quebra de linha (CRLF ou LF) e o BOM voltam como estavam.
- Detectar mudanças feitas fora do Studio, inclusive o designer inserindo métodos no `x.py` (até a tarefa 8): recarregar sem perguntar quando a aba não tem alterações; perguntar Reload / Keep mine quando tem.
- Explorer e abas: renomear leva a aba junto; apagar fecha a aba.
- O tema do editor (claro ou escuro) segue o do Studio.

## Fora do escopo

- Busca e substituição (tarefa 7). Language server, diagnósticos, autocomplete, ir para definição (tarefas 9 a 12).
- Abrir o `.py` do form a partir do designer e sincronizar aba ativa ↔ form do designer (tarefa 8).
- Configurar fonte, tamanho e tema do editor.
- Arquivos que não são UTF-8 ou passam de 1 MB: continuam sem abrir (mensagem "Cannot display this file").
- Reordenar abas arrastando, dividir o editor, Ctrl+Tab entre abas, "Save As".
- Preservar arquivos com quebras de linha misturadas (ver "Arquivo em disco").

## Antiobjetivos

- Perder código: nenhuma ação fecha uma aba alterada, recarrega por cima de alterações ou fecha o Studio sem perguntar. Salvar por cima de uma mudança feita fora do Studio também pergunta.
- Mudar bytes que o usuário não editou: abrir e salvar sem editar deixa o arquivo idêntico (para arquivos com uma única quebra de linha).
- Memória crescendo com o número de abas.
- Lógica de abas e de arquivo dentro da interface: o que decide prévia, fixação, marca de alteração, leitura e escrita fica testável sem Flet.

## Abordagens consideradas

1. **Um único Monaco com um documento (*model*) por aba (escolhida).** A barra de abas é Flet; embaixo há um único WebView. Cada aba é um *model* do Monaco, com desfazer próprio; trocar de aba troca o *model* e restaura cursor e rolagem (`saveViewState`/`restoreViewState`). A memória não cresce com as abas, e o language server (tarefas 9 a 12) também trabalha por documento. Custa mexer no JavaScript e na ponte da tarefa 4.1, e recompilar o cliente.
2. **Um Monaco (um WebView) por aba.** Simples do lado do Python, mas cada WebView custa memória (o primeiro, ~450 MB na medição da tarefa 4.1) e todas precisariam ficar montadas: no Flet, esconder um controle o destrói, e o Monaco recarregaria a cada troca.
3. **Um Monaco trocando o texto inteiro a cada aba.** Perde desfazer, cursor e rolagem de cada arquivo. Descartada.

## Design

### Ponte com o Monaco (`pydei-editor`)

O `CodeEditor` passa a trabalhar com documentos identificados por um `uri` (texto; o Studio usa o caminho absoluto do arquivo em forma de URI `file:///`). A propriedade `value` e os métodos `get_value`/`set_value` da tarefa 4.1 saem; o `demo` passa a abrir um documento.

| Python → página | Efeito |
|---|---|
| `open_document(uri, text, language, read_only)` | cria o *model* (texto com `\n`) e o mostra |
| `show_document(uri)` | guarda o estado de vista do *model* atual, mostra o outro, restaura o estado dele, aplica `readOnly` do documento |
| `close_document(uri)` | descarta o *model* |
| `replace_text(uri, text)` | troca o texto (recarregar do disco); vira o novo ponto "salvo" |
| `mark_saved(uri)` | o texto atual vira o ponto "salvo" |
| `get_text(uri) -> str` | texto com `\n` (requisição com resposta) |
| `rename_document(old_uri, new_uri, language)` | troca o `uri` mantendo texto, desfazer e estado de vista |

| Página → Python | Dados |
|---|---|
| `on_change` | `{"uri", "dirty"}`, só quando `dirty` muda |
| `on_shortcut` | `{"key"}` (já existe) |
| `on_ready` | já existe |

- **Marca de alteração exata:** a página guarda, por *model*, o `getAlternativeVersionId()` do ponto salvo; `dirty` é "versão atual ≠ versão salva". Desfazer até o ponto salvo tira o `●`.
- `read_only` passa a ser por documento (o `_ui.py`); `dark`, `shortcuts` e `aria_label` continuam propriedades do controle.
- Mensagens para um `uri` desconhecido são ignoradas (corrida com fechar a aba).

### Arquivo em disco (`pydei.designer.textfile`, sem Flet, 100% de cobertura)

- `read_text_file(path) -> TextFile`: lê os bytes; recusa acima de 1 MB e o que não é UTF-8 (`TextFileError`); guarda `bom: bool`, `eol: "\r\n" | "\n"` (CRLF se o arquivo tem algum `\r\n`, senão LF) e o texto normalizado para `\n`; guarda a assinatura do disco (`mtime_ns`, `size`).
- `write_text_file(path, text, bom, eol) -> Signature`: converte `\n` para o `eol`, repõe o BOM, grava e devolve a nova assinatura.
- `disk_signature(path) -> Signature | None` (`None` se o arquivo sumiu).
- Arquivo com quebras de linha misturadas é salvo com uma só (a que tiver `\r\n` vira CRLF inteiro). Fica registrado em `docs/pendencias.md`.

### Abas (`pydei.studio.tabs`, sem Flet, testável)

`TabSet` guarda a lista de abas e a ativa. Cada `Tab`: `path`, `preview: bool`, `dirty: bool`, `read_only: bool`, `bom`, `eol`, `signature`, `deleted: bool`.

- `open(path, preview=True)`: se já existe aba do arquivo, ativa (e fixa se `preview=False`); senão, se `preview` e existe aba de prévia, ela é substituída (a aba de prévia nunca tem alterações, porque editar fixa); senão cria a aba depois da ativa.
- `pin(path)`; `set_dirty(path, dirty)` (editar fixa); `close(path)` devolve a próxima ativa (a da direita, senão a da esquerda); `rename(old, new)` (também para pastas: todos os caminhos dentro); `remove_deleted(paths)`.
- `dirty_tabs()` para Save All e para fechar o Studio.

### Área do editor (`pydei.studio.editor_area`, Flet)

Barra de abas (uma linha rolável na horizontal) sobre o `CodeEditor`. Cada aba: nome do arquivo (itálico se prévia; com "(deleted)" se sumiu do disco), `●` se alterada, `×`. Clique ativa; clique duplo fixa; `×` fecha. Sem abas, a área mostra "Open a file from the Explorer". O `_ui.py` abre somente leitura, com "read only" no título da aba.

- **Atalhos:** o `CodeEditor` registra `ctrl+s` e `ctrl+w` como *shortcuts* (com o foco no Monaco o Flutter não recebe as teclas); o `page.on_keyboard_event` da janela principal faz o mesmo quando o foco está fora dele. A tarefa 4.1 já leva o foco para o Monaco quando o percurso do Tab chega ao WebView; verificar.
- **Salvar:** `get_text` → `write_text_file` → `mark_saved`. Antes de gravar, compara a assinatura do disco: se mudou, pergunta "changed on disk" com **Overwrite / Reload / Cancel**.
- **Mudança fora do Studio:** conferida quando a janela principal recebe `FOCUS`, quando uma aba é ativada e antes de salvar. Aba sem alterações: recarrega (`replace_text`) sem perguntar. Aba alterada: pergunta **Reload / Keep mine**; Keep mine guarda a nova assinatura (não pergunta de novo pela mesma mudança). Arquivo sumiu: a aba fica, marcada "(deleted)"; salvar recria o arquivo.
- **Fechar aba alterada:** **Save / Don't Save / Cancel**.
- **Tema:** `dark` segue o brilho efetivo do Studio (`page.theme_mode`, e com `SYSTEM` o `page.platform_brightness`).

### Integrações na janela principal

- O Explorer chama `editor_area.open(path, preview=True)` para arquivos que não são `.pydeiform` (como hoje); renomear chama `editor_area.renamed(old, new)`; apagar chama `editor_area.deleted(paths)`, que fecha as abas sem perguntar (a confirmação de apagar já avisou). O visualizador da tarefa 5 sai.
- **File:** Save (aba ativa) e Save All (abas e form). Ctrl+S na janela do designer continua salvando o form.
- **Run:** Save All antes de executar. Se algum salvamento for cancelado (por exemplo, Cancel no aviso de mudança no disco), o Run não executa. *(Decisão de implementação.)*
- **Fechar o Studio:** se há abas ou form alterados, um diálogo lista os nomes e oferece **Save All / Don't Save / Cancel**; substitui o "Discard?" atual.
- **Diálogo de três botões:** `dialogs.choose(page, title, message, options) -> int | None` (`None` = fechado sem escolher, tratado como Cancel).
- **Designer e `x.py`:** quando o designer insere um método (`ensure_method`), o `.py` muda no disco e a aba dele segue a regra de "mudança fora do Studio". A coordenação completa é da tarefa 8.

### Testes

- `pydei.designer.textfile`: BOM, CRLF, LF, abrir e salvar sem editar gera bytes idênticos, limite de 1 MB, não UTF-8, assinatura, arquivo sumido. 100% de linhas e ramos.
- `pydei.studio.tabs`: as regras de prévia (substituir, fixar ao editar, clique duplo, abrir arquivo já aberto), fechar e a próxima ativa, renomear arquivo e pasta, apagar, `dirty_tabs`.
- `CodeEditor`: cada método envia a mensagem certa; `get_text` devolve a resposta (como os testes da tarefa 4.1).
- O JavaScript da ponte é verificado no demo e no Studio (não há testes de JavaScript no projeto).
- Interface: verificação manual no `examples/hello`, registrada no fechamento.

## Pronto quando

- Abrir vários arquivos pelo Explorer usa a aba de prévia; editar ou clicar duas vezes fixa; `●` aparece e some ao desfazer até o ponto salvo.
- Ctrl+S (com o foco no Monaco e fora dele) e Save All salvam; abrir e salvar sem editar um arquivo CRLF com BOM deixa os bytes idênticos.
- Fechar uma aba alterada e fechar o Studio perguntam Save / Don't Save / Cancel, e Cancel não perde nada.
- Alterar um arquivo aberto num editor externo recarrega a aba sem alterações e pergunta na aba alterada.
- Criar um evento no Inspector com o `.py` do form aberto atualiza a aba.
- Renomear e apagar pelo Explorer acompanham as abas.
- Testes, ruff e 100% de cobertura em `pydei.designer` verdes no 3.12 e no 3.14.
