# Correções rápidas de pendências (tarefa 13.1)

Tarefa 13.1 de `TAREFAS02.md`. Escopo aprovado pelo usuário em 24/12/2026: os itens de `docs/pendencias.md` que evitam perder código ou deixar o usuário sem resposta, e os ajustes pequenos.

## Desenho

- **Apagar no Explorer:** a confirmação lista os arquivos apagados que têm alterações não salvas numa aba.
- **Salvar sem resposta do editor:** se o editor não devolver o texto (vazio, prazo estourado ou cliente encerrado), o Studio mostra uma mensagem, não grava nada e a aba continua alterada.
- **App que não inicia:** o erro do `Popen` vai para o console, com o caminho do Python usado.
- **Tema "System":** quando o Windows troca de tema, o Monaco e a logo acompanham. Com Dark ou Light escolhido, nada muda.
- **Seleção do `pass`:** as linhas são contadas só por `\n`, como no Monaco.
- **Stop e Run:** `runner.stop()` roda numa thread, para não parar a interface.
- **CI:** o token só tem leitura, e os jobs `lint` e `docs` usam `UV_LOCKED=1`. O job de testes não usa: a variável chegaria ao `uv sync` do teste que cria um projeto novo, que ainda não tem `uv.lock`.
- **Limpeza:** sai o texto `cannot_display`, e a assinatura de `create_form` na especificação é corrigida.

## Abordagens

- **Apagar no Explorer:** oferecer "Save" foi descartado, porque não faz sentido salvar um arquivo que vai para a Lixeira. O aviso segue o que já existe para o form.
- **Tema:** reaproveitar o `set_theme` inteiro foi descartado, porque ele também grava a preferência; só a parte que restiliza é reaproveitada.
