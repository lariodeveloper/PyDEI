# Validação técnica do editor — design

Tarefa 4 do `TAREFAS02.md`. Requisitos: RF-015, RF-016, §23.2 ("Recursos do editor de código além do `flet-code-editor`").

## Intenção

Antes de construir o editor (tarefas 6, 7, 11 e 12), decidir **qual base de editor consegue crescer, ao longo das versões, até um editor do nível do VS Code**. A 0.2 é só o primeiro degrau: a pergunta não é "dá para fazer o que a 0.2 pede?", e sim "esta base aguenta o que vem depois, ou vamos ter de trocá-la no meio do caminho?".

O resultado é uma **decisão escrita**, com evidências. Não é código de produto.

## Objetivos

- Comparar quatro candidatos contra uma lista de capacidades do nível do VS Code (abaixo).
- Confirmar na prática, por protótipos, os itens de maior risco dos dois finalistas, incluindo os cinco testes originais da tarefa.
- Medir o custo real do caminho "controle Flutter próprio" (`flet build`), para que ele seja um plano B com custo conhecido.
- Registrar a decisão e ajustar as tarefas 6, 7, 11 e 12 conforme ela.

## Fora do objetivo

- Construir o editor ou qualquer recurso dele (tarefas 6 em diante).
- Escolher o cliente LSP ou o `pylsp` (tarefa 9).
- Decidir o empacotamento dos apps gerados (§23.2, antes da 0.5). Aqui só se mede o `flet build` **do Studio**.

## Antiobjetivos (fracasso mesmo que "funcione")

- Escolher uma base que atende a 0.2 mas tem teto baixo conhecido (por exemplo, sem como ter vários cursores ou hover sem reescrever por dentro).
- Decidir com base só em documentação para itens que podem enganar (foco, atalhos, latência).
- Deixar código de protótipo virar código de produto.

## Restrições

- Flet fixado em **1.1.4** (`flet`, `flet-desktop`). Windows apenas.
- Dependências com licença permissiva. Ferramentas de análise embarcadas devem ser Python puro (RNF-014); isso **não** impede JavaScript estático de interface (Monaco), que roda no WebView e não precisa de Node.js em execução.
- `pydei.core` e `pydei.designer` continuam sem importar `flet`.
- **Decidido com o dono:** compilar o próprio Studio com `flet build` é aceitável. Isso mantém no páreo os candidatos 2 e 3.
- `spikes/` está no `.gitignore`: os protótipos não são versionados. **Toda evidência necessária precisa estar escrita neste documento** (números, versões, o que funcionou e o que não).

## Candidatos

1. **`flet-code-editor` como está** (sobre `flutter_code_editor`), com recursos montados em volta dele em Python/Flet. Lado Flutter já incluído no cliente desktop 1.1.4; falta o pacote Python `flet-code-editor`.
2. **Controle Flutter próprio**: fork do `flutter_code_editor`, ou extensão Flet sobre outro editor Flutter (por exemplo `re_editor`). Exige `flet build` do Studio.
3. **Editor do zero** (em Flutter, como extensão Flet). Exige `flet build`.
4. **Monaco num WebView** (`flet_webview`, incluído no cliente 1.1.4; Windows via WebView2). Monaco é o editor do VS Code, MIT. O Python conversa com ele por mensagens (JavaScript ↔ Python).

## Abordagens consideradas para a investigação

- **A) Protótipo de tudo:** dados práticos para todos, mas caro, e um protótipo não mostra a viabilidade de um editor do zero.
- **B) Funil: papel primeiro, protótipo nos finalistas, mais um "hello" de `flet build`.** ← **escolhida pelo dono.** Gasta esforço onde há incerteza; os itens que o papel pode errar são confirmados em protótipo.
- **C) Apostar só no Monaco:** mais rápido se der certo, mas um problema sério do WebView só apareceria no fim e sem comparação.

## Lista de capacidades (critério de avaliação)

Para cada candidato e cada item, uma classificação:
**Nativo** (o candidato faz) · **Em volta** (dá para montar sem mexer nele) · **Por dentro** (exige fork/código Flutter) · **Impossível** · **Desconhecido**.

*Decisão de quem escreveu (ajustável):* "Desconhecido" não elimina. Mas um item da 0.2 (C1–C8, C13, C18) não pode terminar a etapa 2 como "Desconhecido" para um finalista: ou é confirmado em protótipo, ou o finalista perde. Itens de "depois" podem ficar "Desconhecido", desde que isso esteja escrito na decisão.

**Limites de aprovação** (*decisão de quem escreveu*; RNF-004/005 só cobrem autocomplete e diagnósticos):
- digitar com 2 000 linhas: a tecla aparece na tela sem atraso perceptível (alvo < 50 ms; medido por cronômetro de eventos ou, se não der, por gravação de tela);
- rolar 2 000 linhas sem travadas visíveis; 10 000 linhas só registra o resultado, não elimina;
- ida e volta Python ↔ JavaScript (Monaco): p95 < 50 ms, para não comer o orçamento de 500 ms do autocomplete;
- abrir um arquivo de 2 000 linhas: < 1 s.

| # | Capacidade | Versão em que importa |
|---|---|---|
| C1 | Destaque de sintaxe Python e indentação automática | 0.2 |
| C2 | Lista de sugestões junto ao cursor, aberta por "." e Ctrl+Espaço, navegação por teclado | 0.2 |
| C3 | Atalhos com o editor em foco (Ctrl+Espaço, F12, Ctrl+F, Ctrl+S, Alt+←) sem o editor engolir a tecla | 0.2 |
| C4 | Diagnósticos: marca na margem **e** sublinhado no texto, com a mensagem visível | 0.2 |
| C5 | Selecionar um intervalo e rolar até uma linha a partir do Python | 0.2 |
| C6 | Desempenho: arquivo de 2 000 linhas (abrir, digitar, rolar) e de 10 000 linhas | 0.2 / depois |
| C7 | Edições incrementais (saber o que mudou sem reenviar o texto inteiro) | 0.2 (LSP `didChange`) |
| C8 | Preservar o texto exato (CRLF, BOM, tabs) no ida e volta | 0.2 |
| C9 | Hover (texto ao passar o mouse) e ajuda de assinatura | depois |
| C10 | Vários cursores e seleção em coluna | depois |
| C11 | Decorações e textos inline (inlay hints, realce de ocorrências) | depois |
| C12 | Margem com breakpoints clicáveis e linha atual do depurador | depuração |
| C13 | Busca e substituição com realce de todos os resultados | 0.2 (tarefa 7) |
| C14 | Minimapa | depois |
| C15 | Visão de diferenças lado a lado | depois |
| C16 | Atalhos configuráveis pelo usuário | depois |
| C17 | Acessibilidade com leitor de tela (Narrador/NVDA) | 1.0 (RNF de acessibilidade) |
| C18 | Tema seguindo o Studio (claro/escuro) | 0.2 |
| C19 | Custo de manutenção: quem mantém, ritmo de releases, licença, acoplamento a versões do Flet | sempre |

## Etapas

### Etapa 1 — Avaliação no papel

Ler documentação e código-fonte de `flet-code-editor` (Python e Dart), `flutter_code_editor`, `re_editor`, `flet_webview`/`webview_flutter_windows` e da API do Monaco. Preencher a tabela C1–C19 para os quatro candidatos. Para o candidato 3, uma estimativa de esforço (ordem de grandeza) para chegar a C1–C13. Registrar licença e versão de cada peça.

**Saída:** a tabela preenchida e a escolha dos **dois finalistas**, com o motivo. Se o papel já eliminar claramente um candidato, dizer por quê.

### Etapa 2 — Protótipos dos dois finalistas

Em `spikes/editor-<candidato>/`, fora do workspace (`uv run --with ...`, sem alterar `pyproject.toml`). Cada protótipo mede, no mínimo:

- os cinco testes originais: sugestões junto ao cursor (C2), atalhos em foco (C3), 2 000 linhas (C6), mensagem dos diagnósticos (C4), selecionar e rolar até uma linha (C5);
- C17 com NVDA (obrigatório);
- os itens de maior risco ainda "Em volta" ou "Desconhecido" após a etapa 1, entre C7, C9, C10 e C12;
- para o Monaco: latência de ida e volta Python ↔ JavaScript (mediana e p95 de 100 mensagens), foco do teclado entre o WebView e o resto do Studio, e se ele funciona offline (arquivos do Monaco locais, sem CDN).

Medições de tempo com números, e a máquina onde foram feitas.

### Etapa 3 — "Hello" de controle Flutter próprio

Uma extensão Flet mínima (um widget Flutter qualquer, com uma propriedade e um evento) usada por um app Flet compilado com `flet build windows`. Mede: o que precisou ser instalado, tempo do primeiro build e de um build incremental, tamanho da saída, e se o Studio poderia ser distribuído assim. Também mede **o ciclo de desenvolvimento**: se dá para continuar usando `uv run pydei-studio` a partir do código, apontando para um cliente compilado uma vez (só recompilando quando o código Dart muda), e o que isso muda no CI (tarefa 1). Não é um editor.

## Decisão e onde registrá-la

Ao final, uma seção **Resultados** é acrescentada a este documento, com a tabela, as medições e a decisão: qual base, por quê, o que fica "em volta" e o plano B. Depois:

- requisitos §23.1: a decisão; §23.2: remover ou reescrever o item do editor;
- especificação técnica §13: a decisão técnica;
- `TAREFAS02.md`: ajustar as tarefas 6, 7, 11 e 12 (escopo, perguntas, e se a escolha do candidato 2/3 acrescenta uma tarefa de `flet build` do Studio);
- `docs/pendencias.md`: o que ficou sem medir.

A decisão segue a ordem: o candidato que chega a C1–C13 com menos "Por dentro" e sem "Impossível"; desempate forte por C17 (acessibilidade), depois C19.

**Decidido com o dono:**
- **A base definitiva é construída já na 0.2.** Não há transição (por exemplo, `flet-code-editor` agora e troca depois). Se o vencedor exigir `flet build` do Studio, a 0.2 ganha essa tarefa, e as tarefas 6, 7, 11 e 12 são reescritas sobre a base escolhida.
- **C17 (leitor de tela) é desempate forte, com teste obrigatório na etapa 2** em ambos os finalistas (NVDA lê a linha atual e o texto digitado). Só elimina um candidato se o leitor de tela não ler nada do editor.

## Deixado para quem executa

- Escolha do editor Flutter alternativo ao `flutter_code_editor` no candidato 2 (além do `re_editor`, outros que apareçam na pesquisa).
- Organização interna dos protótipos e do código de medição.
- Os itens de risco exatos da etapa 2, a partir do resultado da etapa 1.
