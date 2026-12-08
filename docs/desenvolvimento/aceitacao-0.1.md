# Aceitação da versão 0.1

Data: 2026-12-08. Ambiente: Windows 11, Python 3.14.10 (venv do workspace) e 3.12.16, Flet 1.1.4.

O projeto `examples/hello` foi criado e montado pelo próprio Studio (`uv run pydei-studio examples/hello`), sem editar o JSON. Os eventos foram criados pelo Object Inspector, e os corpos dos métodos foram escritos à mão em `main_window.py`, junto com um comentário manual.

As verificações manuais foram feitas com entrada simulada (mouse e teclado enviados ao Windows) e capturas de tela. Ninguém operou o Studio diretamente.

## Resultado por critério (especificação, seção 10)

| # | Critério | Como foi verificado | Resultado |
|---|---|---|---|
| 1 | Formulário criado sem editar o JSON | O Studio criou o projeto ("New project: Yes"). TextField, Row, dois Buttons e Label foram arrastados da paleta; nomes e textos foram definidos pelo Inspector. O `.pydeiform` final tem a árvore esperada. | Passou |
| 2 | Adicionar, reordenar e mover entre containers | Pela área de design: `status` movido da Column para dentro da Row e de volta; `async_button` reordenado antes de `sync_button` e de volta. A árvore de componentes acompanhou cada mudança. Os testes de `add_component` e `move_component` passam. | Passou |
| 3 | Propriedades alteradas pelo Object Inspector | Renomeações (`textfield1` → `text_field1`, `button1` → `sync_button` etc.), `label`, `text`, `value` e `wrap` foram editados pelo Inspector e refletidos no desenho e no arquivo. Os testes de `set_prop` passam. | Passou |
| 4 | Salvar e reabrir sem perda | Salvo com Ctrl+S, Studio fechado e reaberto: árvore e desenho idênticos. Um novo Save gerou um arquivo byte a byte igual ao anterior (`cmp`). O teste de ida e volta passa. | Passou |
| 5 | Métodos síncrono e assíncrono sem congelar | Clique em "Sync 3s" e, logo depois, digitação no `text_field1`. A captura durante a espera mostra o texto digitado e "sync working...", e 3,5 s depois mostra "sync done". O mesmo vale para "Async 3s" ("async working..." → "async done"). Os testes de despacho passam. | Passou |
| 6 | Formulário executado pelo runtime Flet | Run no Studio abre a janela "Main Window" com o formulário. | Passou, depois da correção abaixo |
| 7 | Alterações visuais não apagam código manual | Depois de editar `main_window.py` à mão (imports, comentário e dois métodos), `on_change` do `text_field1` foi criado pelo Studio. O `diff` mostra só a adição de `on_text_field1_change` no fim da classe. | Passou |
| 8 | Criação de método preserva o arquivo byte a byte | Os testes de referência da seção 6.3 (12 pares antes/depois, com BOM, CRLF e comentários) passam. O `diff` do critério 7 confirma o caso real. | Passou |
| 9 | Formulário se reorganiza ao redimensionar | Com a janela do app estreitada para 260 px, os botões da Row (`wrap` ligado) passam para linhas separadas. | Passou |
| 10 | Core testável sem Flet | `test_boundaries` (subprocesso) confirma que `pydei.core` e `pydei.designer` não importam `flet`. A cobertura é de 100% de linhas e ramos. | Passou |
| RF-021 | Executar sem o Studio | `python src/main.py`, a partir de `examples/hello`, com o Python do workspace (que tem o runtime instalado), abre o app. Os critérios 5 e 9 foram verificados nessa execução. | Passou, com a observação abaixo |

## Problema encontrado e corrigido

**Row com `wrap` aparecia como uma caixa cinza no app.** O Flet 1.1.4 envolve em `Expanded` qualquer controle cujo `expand` não seja `None`, inclusive `False`. Dentro de um `Wrap` do Flutter, isso é um erro de layout, e o modo release mostra uma caixa cinza. Como o renderizador aplica todos os valores padrão, todo botão recebia `expand=False`.

A correção faz `apply_prop` gravar `None` quando `expand` é falso. O teste `test_expand_false_is_left_unset` cobre o caso, e o commit é `fix(runtime): leave expand unset when false so wrapping rows render`.

## Observações

- **RF-021:** `uv run python src/main.py` dentro de `examples/hello` não funciona enquanto `pydei-runtime` não estiver publicado no PyPI. O uv cria um ambiente próprio para o projeto e não encontra o pacote. O requisito pede `python main.py` com o runtime instalado, e isso funciona.
- **Ruff:** `examples/` ficou fora do ruff do repositório. O `main.py` gerado segue o modelo da seção 6.4, mas a regra de imports do repositório trata `pydei` como pacote próprio, e no projeto do usuário ele é uma dependência externa.
- **Cosméticos, adiados:**
  - Na área de design, um componente com `expand` não preenche o espaço.
  - Os painéis da coluna esquerda têm larguras diferentes.
  - O Inspector perde o foco depois de cada edição aplicada, porque é reconstruído a cada mudança.

## Suíte completa

| Comando | Resultado |
|---|---|
| `uv run pytest -v` | 167 passed |
| `uv run pytest packages/pydei-core packages/pydei-designer --cov=... --cov-branch --cov-fail-under=100` | 131 passed, cobertura 100% |
| `uv run ruff check . && uv run ruff format --check .` | sem problemas |
| `uv run --python 3.12 pytest` (venv separado via `UV_PROJECT_ENVIRONMENT`) | 167 passed |
| `uv run --python 3.14 pytest` | 167 passed |
