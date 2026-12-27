# Configuração do projeto

Tarefa 19 do `TAREFAS04.md`. Aprovada em 2026-12-27.

## Objetivo

Definir os dados do aplicativo e as bibliotecas do projeto sem abrir o `pyproject.toml` nem um terminal. Menu **Project > Project Settings…**, com duas abas. Nada muda antes do Save.

## Aba Application

| Campo | Onde fica |
|---|---|
| Icon | `src/assets/icon.ico` |
| App name | `product` em `[tool.flet]`; sem ele, vale o `name` de `[project]` |
| Version, Description | `[project]` |
| Company, Copyright | `[tool.flet]` |
| Main form | `main_form` em `[tool.pydei]`, e as linhas do `src/main.py` que abrem o formulário |

- Só o que mudou é gravado, e o resto do arquivo fica byte a byte igual.
- **O `name` de `[project]` nunca muda.** A pasta do banco de dados do projeto padrão depende dele.
- **Título da janela.** É do formulário, porque cada janela tem o seu. O formulário principal de um projeto novo nasce com o nome do aplicativo. Ao mudar o App name, o título do formulário principal muda junto se ainda for igual ao nome antigo.
- **Ícone.** PNG, JPG, BMP, WebP ou ICO. A imagem é centralizada num quadrado transparente e gravada em nove tamanhos, de 16 a 256; um `.ico` é copiado como está. O runtime usa esse arquivo na janela, e o `flet build` já procura por ele. O Pillow (MIT-CMU) passa a ser dependência do Studio, não dos aplicativos.
- **Main form.** `main_form` sozinho só decide o que o Studio abre: quem inicia o aplicativo é o `src/main.py`. Por isso o Studio mostra as linhas do `main.py` que mudam e pede confirmação, como ao renomear um formulário. Se não reconhecer o código, avisa que a troca no `main.py` fica por conta da pessoa. Um Dialog não aparece na lista, porque `run()` não o aceita.

## Aba Libraries

- A mesma lista rolável do projeto customizado, com o que o projeto já tem marcado. Um item fica marcado quando todos os seus pacotes estão no `pyproject.toml`.
- Marcar e salvar instala; desmarcar e salvar remove. Se algum arquivo `.py` ainda importa o que sai, a confirmação lista os arquivos.
- **Só bibliotecas.** A tela não cria a pasta `db` nem outro código. Por isso um item não arrasta outro: no projeto customizado, é o código pronto do Database que precisa do App folders.
- O `uv add --frozen` e o `uv remove --frozen` editam o arquivo, e o `uv sync` de sempre instala, com o andamento no Console. O uv põe as dependências uma por linha.
- **Se a instalação falhar**, o `pyproject.toml` e o `uv.lock` voltam ao que eram, e o erro fica no Console.
- No modo restrito a aba fica desabilitada: o uv não pode rodar.

## Alternativas descartadas

- **Editar a lista de dependências por conta própria:** o uv já faz isso, com comentários e grupos.
- **`uv add` direto, sem `--frozen`:** resolve e instala por um caminho sem andamento no Console nem parada do language server.
- **Trocar `[project].name`:** o aplicativo perderia o banco de dados.
