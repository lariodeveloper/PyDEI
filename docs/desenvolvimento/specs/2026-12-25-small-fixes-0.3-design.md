# Pequenas correções da 0.3

Seis itens de `docs/pendencias.md`, escolhidos depois da tarefa 10. Os da busca e o "Copy all" foram adiantados da 0.4.

- **Form salvo durante a depuração:** `StudioState.on_saved(path)` avisa quando o conteúdo do form muda no disco, e a barra de status mostra "Code changed", como nos arquivos do editor. Salvar sem mudança não avisa.
- **Copy all:** botão no Console, ao lado do Clear, que copia as linhas guardadas (até 5 000), inclusive as que não foram desenhadas.
- **Código de saída:** se o app terminou sozinho enquanto o Stop começava, o Console mostra o código. "Process stopped" fica para o app que o Studio pediu para fechar ou encerrou. O aviso de saída espera essa decisão.
- **Clear fora do loop do Flet:** não era um problema. O Flet 1.1.4 chama os handlers síncronos no próprio loop, então o Clear nunca roda ao mesmo tempo que o `flush_loop`. O item saiu da lista sem mudar o código.
- **Enter na busca:** cancela a busca marcada pela digitação.
- **Erro inesperado na busca:** aparece no painel, e o traceback vai para o stderr.
