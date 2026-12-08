# Validação técnica do editor — plano

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** decidir, com evidências, qual base de editor (flet-code-editor, controle Flutter próprio, editor do zero, ou Monaco num WebView) chega ao nível do VS Code, e reescrever as tarefas 6, 7, 11 e 12 sobre ela.

**Architecture:** funil em três etapas: avaliação no papel dos quatro candidatos, protótipos descartáveis dos dois finalistas, e um "hello" de extensão Flet compilado com `flet build windows`. Toda evidência vai para a seção **Resultados** da spec; os protótipos ficam em `spikes/` (no `.gitignore`) e não são versionados.

**Tech Stack:** Python 3.14, Flet 1.1.4 (`flet`, `flet-desktop`), `flet-code-editor`, `flet-webview`, Monaco (arquivos locais), Flutter/Dart (só na tarefa 4), NVDA.

**Spec:** `docs/desenvolvimento/specs/2026-12-08-editor-validation-design.md`

## Global Constraints

- Flet fixado em 1.1.4; Windows apenas.
- Nenhuma mudança em `packages/` nem em `pyproject.toml`. Protótipos rodam com `uv run --with <pacote>==<versão> python spikes/<pasta>/main.py`.
- Protótipos só em `spikes/editor-*/`. Nada deles vira código de produto.
- Licenças permissivas; registrar licença e versão de cada peça avaliada.
- Monaco: arquivos locais, sem CDN; sem Node.js em execução.
- Limites de aprovação (spec): tecla na tela < 50 ms com 2 000 linhas; abrir 2 000 linhas < 1 s; rolagem de 2 000 linhas sem travadas visíveis; ida e volta Python ↔ JavaScript p95 < 50 ms; 10 000 linhas só registra.
- Classificação por capacidade: Nativo · Em volta · Por dentro · Impossível · Desconhecido. Itens da 0.2 (C1–C8, C13, C18) não podem terminar a tarefa 3 como Desconhecido para um finalista.
- Regra de decisão: menos "Por dentro" em C1–C13 e nenhum "Impossível"; desempate forte por C17, depois C19. Base definitiva já na 0.2, sem transição.
- Toda medição registra máquina, versões e número de repetições.
- Commits em inglês, sem trailer de atribuição ao Claude.

## Review Focus

- Foco do teclado: atalho (Ctrl+S, F12) pressionado com o editor em foco precisa chegar ao Studio, e Tab/Enter dentro do editor não podem ir para outro controle. Coberto na tarefa 2 e 3, teste T3.
- Texto com CRLF e BOM: ida e volta sem alterar bytes (C8). Coberto em T7.
- Arquivo grande colado de uma vez (2 000 linhas): o evento de mudança não pode travar o Studio. Coberto em T6.
- Monaco sem rede: o editor precisa abrir com o Wi-Fi desligado. Coberto em T9 (só Monaco).
- Studio redimensionado ou com tema trocado: a lista de sugestões não pode sair da tela nem ficar ilegível. Coberto em T1 e T10.

---

### Task 1: Avaliação no papel

**Files:**
- Modify: `docs/desenvolvimento/specs/2026-12-08-editor-validation-design.md` (nova seção `## Resultados` → `### Etapa 1 — papel`)

**Interfaces:**
- Produces: tabela C1–C19 × 4 candidatos com classificação e uma linha de fonte por célula (arquivo/linha do código-fonte ou URL da documentação); tabela de peças (nome, versão, licença, último release, mantenedor); estimativa de esforço do candidato 3 para C1–C13 (ordem de grandeza em semanas); os dois finalistas com o motivo.

- [ ] **Step 1:** Ler o pacote Python `flet-code-editor` 1.1.4 (`uv pip download` ou o código no PyPI) e o lado Dart (`flet_code_editor` no repositório do Flet, tag da 1.1.4). Anotar tudo o que ele expõe (propriedades, eventos, métodos).
- [ ] **Step 2:** Ler `flutter_code_editor` (versão usada pelo `flet_code_editor` 1.1.4) e `re_editor` (última versão): API de autocomplete, decorações, vários cursores, margem e semântica de acessibilidade.
- [ ] **Step 3:** Ler `flet-webview` compatível com Flet 1.1.4: plataformas, como o Python executa JavaScript e recebe mensagens (`run_javascript`, canais de mensagem), e se está no cliente pronto (`~/.flet/client/flet-desktop-full-1.1.4/.extensions` lista `flet_webview`). Ler a API do Monaco para C1–C19.
- [ ] **Step 4:** Preencher as tabelas e estimar o candidato 3.
- [ ] **Step 5:** Escolher os dois finalistas pela regra de decisão; se o papel deixar dois empatados por "Desconhecido", ficar com o que tem mais itens da 0.2 Nativos.
- [ ] **Step 6: Verificar:** nenhuma célula vazia; toda célula tem fonte; os finalistas e o motivo estão escritos.
- [ ] **Step 7: Commit**

```bash
git add docs/desenvolvimento/specs/2026-12-08-editor-validation-design.md
git commit -m "docs: paper evaluation of editor candidates (task 4)"
```

---

### Task 2: Protótipo do finalista 1

### Task 3: Protótipo do finalista 2

As duas tarefas têm o mesmo roteiro, aplicado a cada finalista escolhido na tarefa 1.

**Files:**
- Create (não versionado): `spikes/editor-<candidato>/main.py`, `spikes/editor-<candidato>/sample_2000.py`, `spikes/editor-<candidato>/sample_10000.py`; para Monaco, também `spikes/editor-monaco/web/` com o Monaco baixado (versão anotada).
- Modify: spec, seção `### Etapa 2 — <candidato>`.

**Interfaces:**
- Consumes: finalistas e células "Em volta"/"Desconhecido" da tarefa 1.
- Produces: para cada teste abaixo, resultado (passou/falhou/parcial), número medido quando houver, e a classificação final da capacidade; lista dos itens que continuam Desconhecido.

Testes (cada um é um passo; anotar o resultado na spec ao terminar o passo):

- [ ] **T1 (C2):** digitar `self.` e Ctrl+Espaço num texto de exemplo; mostrar uma lista de 20 sugestões fixas vindas do Python **junto ao cursor**; navegar com setas, aceitar com Enter/Tab, fechar com Esc. Repetir com a janela redimensionada e com o cursor na última linha visível.
- [ ] **T2 (C3):** com o editor em foco, Ctrl+Espaço, F12, Ctrl+F, Ctrl+S e Alt+← chegam ao Python; Tab indenta e Enter quebra linha sem sair do editor.
- [ ] **T3 (C4):** marcar erro na linha 10 e aviso na 20; a mensagem aparece (ao passar o mouse ou de outra forma) e o texto fica sublinhado.
- [ ] **T4 (C5):** a partir de um botão, selecionar linha 1500 colunas 4–12 e rolar até ela.
- [ ] **T5 (C6):** abrir `sample_2000.py` (código Python real, ex.: um módulo da stdlib concatenado) — tempo de abertura; atraso da tecla (marcar tempo no evento de tecla e no evento de mudança, ou gravar a tela a 60 fps); rolagem. Repetir com `sample_10000.py` só registrando.
- [ ] **T6 (C6/C7):** colar 2 000 linhas de uma vez; o Studio continua respondendo; anotar se o evento de mudança traz só a diferença ou o texto inteiro.
- [ ] **T7 (C8):** carregar texto com CRLF, BOM e tabs; ler de volta sem editar; comparar bytes.
- [ ] **T8 (C17, obrigatório):** com NVDA ligado, mover o cursor por três linhas e digitar uma palavra; anotar o que o NVDA lê.
- [ ] **T9 (só Monaco):** ida e volta Python ↔ JavaScript, 100 mensagens: mediana e p95; abrir o editor com a rede desligada; alternar foco entre o WebView e um `TextField` do Flet com Tab e com o mouse.
- [ ] **T10 (C18):** trocar o tema do Studio entre claro e escuro com o editor aberto.
- [ ] **T11:** itens de risco que a tarefa 1 deixou "Em volta"/"Desconhecido" entre C7, C9, C10 e C12 — um passo curto para cada um.
- [ ] **Verificar:** nenhum item da 0.2 ficou Desconhecido; todos os números têm máquina e versões.
- [ ] **Commit**

```bash
git add docs/desenvolvimento/specs/2026-12-08-editor-validation-design.md
git commit -m "docs: spike results for <candidate> editor (task 4)"
```

---

### Task 4: "Hello" de extensão Flet com `flet build`

**Files:**
- Create (não versionado): `spikes/editor-flet-build/` (app Flet + extensão Flutter mínima: um widget com uma propriedade `text: str` e um evento `on_tap`).
- Modify: spec, seção `### Etapa 3 — flet build`.

**Interfaces:**
- Produces: o que precisou ser instalado (com versões); tempo do primeiro build e de um build incremental após mudar só Python e após mudar o Dart; tamanho da pasta gerada; se `uv run` de um app Python consegue usar um cliente compilado uma vez (ex.: via variável de ambiente do Flet para o caminho do cliente) e só recompilar quando o Dart muda; o que mudaria no CI (`.github/workflows`).

- [ ] **Step 1:** Instalar o necessário (Visual Studio C++ e Modo de Desenvolvedor, se faltarem; o Flutter SDK vem pelo `flet build`) e anotar.
- [ ] **Step 2:** Criar a extensão mínima e o app; `flet build windows`; anotar tempo e tamanho.
- [ ] **Step 3:** Mudar só Python e recompilar; mudar só o Dart e recompilar; anotar tempos.
- [ ] **Step 4:** Testar rodar o app com `uv run` usando o cliente já compilado; anotar se funciona e como.
- [ ] **Step 5: Verificar:** o widget aparece, a propriedade atualiza a tela e o evento chega ao Python.
- [ ] **Step 6: Commit**

```bash
git add docs/desenvolvimento/specs/2026-12-08-editor-validation-design.md
git commit -m "docs: measure flet build cost for a custom control (task 4)"
```

---

### Task 5: Decisão e documentos

**Files:**
- Modify: `docs/desenvolvimento/specs/2026-12-08-editor-validation-design.md` (`### Decisão`)
- Modify: `docs/desenvolvimento/requisitos-do-projeto.md` (§23.1: nova decisão; §23.2: remover ou reescrever o item "Recursos do editor de código além do `flet-code-editor`")
- Modify: `docs/desenvolvimento/especificacao-tecnica-do-prototipo.md` (§13: decisão técnica)
- Modify: `TAREFAS02.md` (tarefas 6, 7, 11, 12; nova tarefa de `flet build` do Studio se o vencedor exigir; tarefa 4 como Concluída na tabela)
- Modify: `docs/pendencias.md` (o que ficou Desconhecido ou sem medir)

**Interfaces:**
- Consumes: resultados das tarefas 1–4.
- Produces: a decisão (base escolhida, por quê pela regra de decisão, o que fica "em volta", plano B com custo) que as tarefas 6–12 passam a seguir.

- [ ] **Step 1:** Aplicar a regra de decisão aos resultados e escrever `### Decisão` na spec.
- [ ] **Step 2:** Atualizar requisitos §23.1/§23.2 e especificação §13.
- [ ] **Step 3:** Reescrever escopo e perguntas das tarefas 6, 7, 11 e 12 sobre a base escolhida; acrescentar a tarefa de `flet build` do Studio se for o caso (com dependências na tabela); marcar a tarefa 4 como Concluída.
- [ ] **Step 4:** Registrar pendências.
- [ ] **Step 5: Verificar:** `uv run ruff check . && uv run ruff format --check .` e `uv run pytest` continuam passando (nada de código mudou); `graphify update .`.
- [ ] **Step 6: Commit e PR para `develop`**

```bash
git add docs TAREFAS02.md
git commit -m "docs: decide the code editor base (task 4)"
git push -u origin feature/editor-validation
gh pr create --base develop --title "Editor technical validation (task 4)"
```
