# Buscar e substituir em arquivos (0.4, tarefa 15, parte 1)

**Objetivo:** substituir texto em vários arquivos do projeto vendo antes o que muda, e fazer a busca acompanhar o que está nas abas.

A tarefa 15 tem duas PRs. Esta é a da busca; a outra cuida da sessão, das janelas, do Explorer e das abas.

## Decisões

1. **Painel.** Uma seta ao lado da busca abre o campo de substituição. Com ele aberto, cada resultado mostra o texto antigo riscado e o novo. O campo vazio apaga o texto encontrado. Abaixo ficam os filtros "files to include" e "files to exclude".
2. **O que troca.** Uma ocorrência, um arquivo ou tudo. Mais de uma ocorrência pede confirmação, com o total e quantos arquivos fechados serão gravados.
3. **Onde grava.** Arquivo aberto: a troca entra na aba, sem salvar, e é um passo só de Ctrl+Z. Arquivo fechado: grava no disco, sem desfazer, mantendo BOM e fim de linha.
4. **O que nunca troca.** `.pydeiform` e `_ui.py` gerado: aparecem na busca, sem botão de substituir. São do designer.
5. **Arquivo mudado depois da prévia.** Cada resultado guarda a linha inteira que foi lida. Se alguma linha do arquivo não for mais igual, o arquivo inteiro é pulado e o Studio diz qual.
6. **Limite.** Com a lista cortada em 500 resultados, "Replace All" fica desligado. "Replace All" refaz a busca antes de perguntar, para a confirmação valer para o que está na tela.
7. **Grupos.** Com regex: `$1`…`$99`, `$0` ou `$&`, `$$`, `\n`, `\t`, `\\`, como no Ctrl+H. Grupo que não existe fica como foi escrito. Sem regex, o texto é literal.
8. **Filtros.** Padrões separados por vírgula, com as regras do `.gitignore` que o Explorer já usa. Uma pasta vale para tudo dentro dela.
9. **Texto não salvo.** A busca usa o texto das abas alteradas no lugar do disco.
10. **Atualização.** Editar, salvar, descartar ou recarregar o Explorer refaz a busca depois de uma pausa, só com o painel visível. Se nada mudou, a lista não é redesenhada; os arquivos recolhidos continuam recolhidos.

## Alternativas descartadas

- Abrir em abas todos os arquivos alterados: daria desfazer em tudo, mas 100 arquivos abririam 100 abas.
- Substituir dentro do `.pydeiform`: um nome trocado ali quebra a ligação com o código; o designer já tem o renomear.

## Fora desta parte

- Desfazer nos arquivos fechados.
- Busca em mais de uma linha.
