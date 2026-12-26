# Tela inicial e criação de projetos (tarefa 14, parte 1)

Aprovado pelo dono em 2026-12-26, com a maquete das telas. A tarefa 14 sai em dois PRs: este, e depois o modo de confiança (RF-003, §16.1).

## Objetivo

Abrir o Studio sem indicar uma pasta, e criar ou abrir um projeto por dentro dele (RF-001, RF-002).

## Fora do escopo

- Projeto padrão (tarefa 17) e customizado (tarefa 18): as opções aparecem desligadas, com "Not available yet".
- Verificar, baixar e instalar atualizações: a área de novidades é o lugar reservado para isso.
- Modo de confiança: próximo PR. Os dois entram antes da 0.4.0.

## Abordagens

1. **Tela na janela principal, e a janela do designer só depois do projeto (escolhida).** Um caminho só para abrir, e o designer deixa de aparecer vazio na abertura.
2. Uma terceira janela só para a tela inicial. Mais um cliente Flet para abrir, sem ganho.
3. Trocar de projeto dentro da mesma janela. Exige desmontar o editor, o language server, o debugger e a execução; abrir outro Studio dá o mesmo resultado com um processo novo.

## Comportamento

- `pydei-studio` sem argumento mostra a tela inicial. `pydei-studio <pasta>` continua como antes, inclusive a pergunta para criar numa pasta sem projeto.
- **Tela inicial:** New Project e Existing Project no centro, dentro das duas peças do logo; à direita, as novidades da versão. O menu tem File (New Project, Existing Project, Recent Projects, Exit), View > Theme e Help > About.
- **Existing Project:** diálogo de pasta. Uma pasta sem `[tool.pydei]` mostra um erro e a tela continua.
- **New Project:** caixa Use Git, depois as três opções. Blank abre o diálogo de pasta. A pasta escolhida é a do projeto, precisa estar vazia e dá o nome.
- **Projeto em branco:** `pyproject.toml`, `src/main.py` e o formulário `main_window`. As pastas sugeridas (`assets`, `models`, `services`, `tests`) e o `README.md` ficam para o projeto padrão.
- **Use Git:** grava o `.gitignore` e roda `git init`. Vem marcada; sem o Git instalado, fica desligada e diz por quê. Se o `git init` falhar, o projeto abre assim mesmo, com um aviso.
- **Recentes:** até 10 pastas, nas preferências. Uma que não abre mais sai da lista.
- **Com um projeto aberto:** New Project, Existing Project e os recentes abrem outro Studio, sem fechar este.
- A janela do designer só é criada quando o projeto está carregado.
