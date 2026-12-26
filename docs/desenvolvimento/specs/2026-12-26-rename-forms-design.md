# Renomear formulários (tarefa 13 da 0.4)

Aprovado em 2026-12-26.

## Objetivo

Renomear um formulário, inclusive o principal, pelo Explorer ou pelo campo `name` do Inspector, e o
app abrir em seguida sem edição manual.

## Abordagens

- **Só listar os outros arquivos:** deixa o app quebrado, pois o `main.py` sempre importa o
  principal. Recusada.
- **Jedi:** renomeia a classe no projeto, mas recusou o módulo no teste, e não vê abas não salvas.
  Recusada.
- **Parso, com as regras da tarefa 12 (escolhida).**

## O que muda

- Os três arquivos; `_ui.py` é gerado de novo; `form.name` no `.pydeiform`.
- No `.py` do form: as duas classes, o import do `_ui` e os métodos de evento do form com o nome
  padrão. O `title` não muda.
- `pyproject.toml`: `main_form` e `file` das configurações de execução.
- Nos outros `.py` do projeto (menos os ignorados pelo `.gitignore`): imports do módulo e das
  classes, em qualquer nível do arquivo, e os usos do que foi importado. Com `as`, só o import.
  Comentários e textos ficam.
- Nome novo já usado num arquivo afetado: erro com o nome do arquivo, e nada muda.
- Studio: abas, breakpoints, escolha do que executar e designer.

## Fluxo

1. Calcular tudo, com o texto das abas. 2. Perguntar, com as linhas por arquivo; avisar dos arquivos
que serão salvos. 3. Salvar os alterados que entram na mudança. 4. Calcular de novo pelo disco; se
der diferente, parar. 5. Gravar. Se algo falhar, repor o conteúdo de todos os arquivos.

Não entra no undo, e limpa o histórico do designer: os passos guardam o nome antigo.

## Apagar pela metade

Se a Lixeira falhar depois do primeiro arquivo, o Studio fecha o formulário e as abas do que foi
apagado e diz o que sobrou.

## Fora

Imports ao renomear uma pasta; nomes em textos. Em `docs/pendencias.md`.
